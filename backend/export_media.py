"""Turn a ManimGX MP4 into the file Kevin asked for."""

from __future__ import annotations

import subprocess
import zipfile
from pathlib import Path


def _run(cmd: list[str]) -> None:
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        tail = (proc.stderr or proc.stdout or "")[-800:]
        raise RuntimeError(tail or "ffmpeg failed")


def transcode(src: Path, dest: Path, fmt: str, alpha: bool) -> Path:
    src = Path(src)
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    fmt = fmt.lower()
    if fmt == "mp4":
        if dest.resolve() != src.resolve():
            _run(
                [
                    "ffmpeg",
                    "-y",
                    "-i",
                    str(src),
                    "-c:v",
                    "libx264",
                    "-pix_fmt",
                    "yuv420p",
                    "-movflags",
                    "+faststart",
                    "-crf",
                    "18",
                    "-preset",
                    "veryfast",
                    "-an",
                    str(dest),
                ]
            )
        return dest
    if fmt == "prores":
        if not dest.suffix:
            dest = dest.with_suffix(".mov")
        pix = "yuva444p10le" if alpha else "yuv444p10le"
        vf = "format=rgba,colorkey=0x000000:0.08:0.05" if alpha else "format=yuv444p10le"
        _run(
            [
                "ffmpeg",
                "-y",
                "-i",
                str(src),
                "-vf",
                vf,
                "-c:v",
                "prores_ks",
                "-profile:v",
                "4",
                "-pix_fmt",
                pix,
                "-an",
                str(dest),
            ]
        )
        return dest
    if fmt == "webm":
        if not alpha:
            _run(
                [
                    "ffmpeg",
                    "-y",
                    "-i",
                    str(src),
                    "-c:v",
                    "libvpx-vp9",
                    "-pix_fmt",
                    "yuv420p",
                    "-b:v",
                    "4M",
                    "-an",
                    str(dest),
                ]
            )
            return dest
        # libvpx keeps the alpha plane when the source already has one.
        # Key the black out to ProRes 4444 first, then wrap that as WebM.
        keyed = dest.with_suffix(".alpha.mov")
        _run(
            [
                "ffmpeg",
                "-y",
                "-i",
                str(src),
                "-vf",
                "format=rgba,colorkey=0x000000:0.08:0.05",
                "-c:v",
                "prores_ks",
                "-profile:v",
                "4",
                "-pix_fmt",
                "yuva444p10le",
                "-an",
                str(keyed),
            ]
        )
        _run(
            [
                "ffmpeg",
                "-y",
                "-i",
                str(keyed),
                "-c:v",
                "libvpx-vp9",
                "-pix_fmt",
                "yuva420p",
                "-auto-alt-ref",
                "0",
                "-b:v",
                "4M",
                "-metadata:s:v:0",
                "alpha_mode=1",
                "-an",
                str(dest),
            ]
        )
        keyed.unlink(missing_ok=True)
        return dest
    if fmt == "gif":
        _run(
            [
                "ffmpeg",
                "-y",
                "-i",
                str(src),
                "-vf",
                "fps=12,scale=640:-1:flags=lanczos,split[s0][s1];[s0]palettegen=stats_mode=diff[p];[s1][p]paletteuse",
                str(dest),
            ]
        )
        return dest
    if fmt == "png":
        folder = dest if dest.suffix == "" else dest.with_suffix("")
        if folder.suffix:
            folder = folder.with_suffix("")
        folder.mkdir(parents=True, exist_ok=True)
        pattern = str(folder / "frame_%04d.png")
        vf = "format=rgba,colorkey=0x000000:0.08:0.05" if alpha else "format=rgb24"
        _run(["ffmpeg", "-y", "-i", str(src), "-vf", vf, pattern])
        zip_path = folder.with_suffix(".zip")
        with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_STORED) as archive:
            for frame in sorted(folder.glob("frame_*.png")):
                archive.write(frame, frame.name)
        return zip_path
    raise ValueError(f"Unknown format {fmt}")
