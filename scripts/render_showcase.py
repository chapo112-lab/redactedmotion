#!/usr/bin/env python3
"""Six proof films, plus a transparent WebM of the first. Writes ~/Moshes/motion and showcase/out."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from backend.beats import detect  # noqa: E402
from backend.export_media import transcode  # noqa: E402
from backend.lens_pass import render as lens_render  # noqa: E402
from backend.paths import motion_dir  # noqa: E402

MANIM = ROOT / ".venv" / "bin" / "manimgx"
WIDTH, HEIGHT, FPS = 1280, 720, 24
SHOW = motion_dir() / "showcase"
OUT = ROOT / "showcase" / "out"
SHOW.mkdir(parents=True, exist_ok=True)
OUT.mkdir(parents=True, exist_ok=True)


def manimgx(name: str, filename: str, cls: str, params: dict, seconds: float) -> Path:
    params = {
        "color": "#C6FF4A",
        "color2": "#7EE7FF",
        "stroke": 2,
        "speed": 0.8,
        "sync": "off",
        "duration": seconds,
        **params,
    }
    dest = SHOW / f"{name}.mp4"
    env = os.environ.copy()
    env["MOTION_PARAMS"] = json.dumps(params)
    cmd = [
        str(MANIM),
        "render",
        str(ROOT / "backend" / "scenes" / filename),
        cls,
        "-r",
        f"{WIDTH}x{HEIGHT}",
        "--fps",
        str(FPS),
        "--preset",
        "veryfast",
        "--crf",
        "20",
        "-o",
        str(dest),
    ]
    print("RENDER", name, flush=True)
    proc = subprocess.run(cmd, env=env, cwd=ROOT, capture_output=True, text=True)
    if not dest.exists() or dest.stat().st_size < 1000:
        raise SystemExit((proc.stdout + proc.stderr)[-2000:])
    print(f"  {dest.name} {dest.stat().st_size} bytes", flush=True)
    return dest


def _measure(video: Path, seconds: float, dest: Path) -> dict:
    subprocess.run(
        ["ffmpeg", "-y", "-ss", f"{seconds:.2f}", "-i", str(video), "-frames:v", "1", str(dest)],
        check=True,
        capture_output=True,
    )
    image = Image.open(dest).convert("RGB")
    arr = np.asarray(image).astype(np.float32)
    luma = 0.2126 * arr[:, :, 0] + 0.7152 * arr[:, :, 1] + 0.0722 * arr[:, :, 2]
    return {
        "mean": round(float(luma.mean()), 2),
        "std": round(float(luma.std()), 2),
        "ink": round(float((luma > 18).mean()), 4),
    }


def frame_at(video: Path, seconds: float, dest: Path) -> dict:
    stats = _measure(video, seconds, dest)
    if stats["std"] < 4 or stats["ink"] < 0.002:
        raise SystemExit(f"blank frame {dest} {stats}")
    return stats


def main() -> None:
    sacred = manimgx("01-sacred", "sacred.py", "SacredFlat", {"figure": "metatron"}, 4)
    lorenz = manimgx("02-lorenz", "lorenz.py", "Lorenz", {}, 4)
    fourier = manimgx(
        "03-fourier-redacted",
        "fourier.py",
        "Fourier",
        {"text": "redacted", "arrows": 18},
        5,
    )
    dots = manimgx("04-dots", "dots.py", "Dots", {"shape": "sphere", "count": 1100}, 4)

    clicks = SHOW / "clicks.wav"
    rate = 22050
    samples = np.zeros(rate * 4, dtype=np.float32)
    for beat in np.arange(0.25, 4.0, 0.5):
        start = int(beat * rate)
        samples[start : start + 180] += np.hanning(180).astype(np.float32)
    sf.write(clicks, samples, rate)
    found = detect(clicks)
    print("BEATS", found["bpm"], len(found["beats"]), found["beats"][:6], flush=True)
    kinetic = manimgx(
        "05-kinetic-beats",
        "kinetic.py",
        "Kinetic",
        {"text": "MOTION", "sync": "beat", "beats": found["beats"], "size": 90},
        4,
    )

    lens = SHOW / "06-lens.mp4"
    print("LENS", flush=True)
    meta = lens_render(sacred, lens, cut="half")
    print(" ", meta["label"], meta["frames"], flush=True)

    webm = SHOW / "01-sacred-alpha.webm"
    print("WEBM", flush=True)
    transcode(sacred, webm, "webm", True)
    gif = SHOW / "01-sacred.gif"
    transcode(sacred, gif, "gif", False)

    clips = [sacred, lorenz, fourier, dots, kinetic, lens]
    report = []
    for clip in clips:
        still = OUT / f"{clip.stem}.png"
        stats = frame_at(clip, 2.0 if clip != fourier else 4.2, still)
        shutil.copy2(clip, OUT / clip.name)
        report.append({"file": clip.name, "bytes": clip.stat().st_size, "frame": stats})
        print(clip.name, stats, flush=True)
    # early vs late fourier, to see the word get drawn
    early = frame_at(fourier, 0.4, OUT / "03-fourier-early.png")
    late = frame_at(fourier, 4.6, OUT / "03-fourier-late.png")
    print("fourier early", early, "late", late, flush=True)
    if late["ink"] <= early["ink"]:
        raise SystemExit("Fourier pen did not draw more ink by the end")
    # The first hit is still in the future here, so the frame can be nearly black.
    k1 = _measure(kinetic, 0.12, OUT / "05-kinetic-early.png")
    k2 = frame_at(kinetic, 3.2, OUT / "05-kinetic-late.png")
    print("kinetic early", k1, "late", k2, flush=True)
    if k2["ink"] <= k1["ink"]:
        raise SystemExit("Kinetic letters did not arrive")
    shutil.copy2(webm, OUT / webm.name)
    shutil.copy2(gif, OUT / gif.name)
    (OUT / "report.json").write_text(json.dumps(report, indent=2))
    print("DONE", flush=True)


if __name__ == "__main__":
    main()
