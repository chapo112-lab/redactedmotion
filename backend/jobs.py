"""One render at a time. Pictures land in ~/Moshes/motion."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import threading
import time
import traceback
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from backend import export_media, lens_pass
from backend.llm_scene import check_code, match_template
from backend.paths import inside, manimgx_bin, media_dir, motion_dir, repo_root

SIZES = {
    "16:9": {
        "draft": (854, 480),
        "720p": (1280, 720),
        "1080p": (1920, 1080),
        "4k": (3840, 2160),
    },
    "9:16": {
        "draft": (480, 854),
        "720p": (720, 1280),
        "1080p": (1080, 1920),
        "4k": (2160, 3840),
    },
    "1:1": {
        "draft": (480, 480),
        "720p": (720, 720),
        "1080p": (1080, 1080),
        "4k": (2160, 2160),
    },
}

SCENES = {
    "sacred": (
        "sacred.py",
        lambda params: "SacredFlat" if str(params.get("figure") or "metatron") == "metatron" else "SacredSolid",
    ),
    "lorenz": ("lorenz.py", lambda _params: "Lorenz"),
    "hopf": ("hopf.py", lambda _params: "Hopf"),
    "fourier": ("fourier.py", lambda _params: "Fourier"),
    "dots": ("dots.py", lambda _params: "Dots"),
    "helicoid": ("helicoid.py", lambda _params: "Helicoid"),
    "kinetic": ("kinetic.py", lambda _params: "Kinetic"),
}


def resolve_rel(rel: str) -> Path:
    root = motion_dir().resolve()
    path = (root / rel).resolve()
    if not inside(path, root) or not path.is_file():
        raise FileNotFoundError(f"No file {rel}")
    return path


def _rel(path: Path) -> str:
    return str(path.resolve().relative_to(motion_dir().resolve()))


class Store:
    def __init__(self) -> None:
        self.jobs: dict[str, dict] = {}
        self.lock = threading.Lock()
        self.executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="motion")

    def submit(self, kind: str, payload: dict) -> dict:
        job_id = uuid.uuid4().hex[:8]
        now = time.time()
        job = {
            "id": job_id,
            "kind": kind,
            "status": "queued",
            "created": now,
            "started": None,
            "finished": None,
            "error": None,
            "message": "",
            "payload": payload,
            "outputs": [],
            "engine": "",
        }
        with self.lock:
            self.jobs[job_id] = job
        self.executor.submit(self._run, job_id)
        return self.snapshot(job_id)

    def snapshot(self, job_id: str) -> dict:
        with self.lock:
            job = self.jobs.get(job_id)
            if not job:
                raise KeyError(job_id)
            data = {key: job[key] for key in job}
        log_path = motion_dir() / "jobs" / job_id / "log.txt"
        if log_path.exists():
            text = log_path.read_text(errors="replace")
            data["log"] = text[-4000:]
        else:
            data["log"] = ""
        data.pop("payload", None)
        return data

    def _log(self, job_id: str, text: str) -> None:
        path = motion_dir() / "jobs" / job_id / "log.txt"
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a") as handle:
            handle.write(text)
            if not text.endswith("\n"):
                handle.write("\n")

    def _run(self, job_id: str) -> None:
        with self.lock:
            job = self.jobs[job_id]
            job["status"] = "running"
            job["started"] = time.time()
        try:
            kind = job["kind"]
            if kind == "scene":
                self._scene(job)
            elif kind == "lens":
                self._lens(job)
            elif kind == "export":
                self._export(job)
            else:
                raise RuntimeError(f"Unknown job {kind}")
            with self.lock:
                job["status"] = "done"
        except Exception as exc:
            self._log(job_id, traceback.format_exc())
            with self.lock:
                job["status"] = "error"
                job["error"] = str(exc).strip()[:900] or "Render failed."
        finally:
            with self.lock:
                job["finished"] = time.time()

    def _scene(self, job: dict) -> None:
        payload = job["payload"]
        scene = payload["scene"]
        if scene == "custom":
            try:
                self._render_code(job, payload["code"])
                return
            except Exception as exc:
                prompt = payload.get("prompt") or ""
                if not prompt:
                    raise
                plan = match_template(prompt)
                job["message"] = (
                    f"The written scene failed ({exc}). Rendered the {plan['scene']} card instead."
                )
                self._log(job["id"], job["message"])
                payload = {**payload, "scene": plan["scene"], "params": plan["params"]}
                scene = plan["scene"]
        if scene not in SCENES:
            raise RuntimeError(f"No card named {scene}.")
        self._render_gallery(job, scene, payload)

    def _render_gallery(self, job: dict, scene: str, payload: dict) -> None:
        filename, class_for = SCENES[scene]
        params = dict(payload.get("params") or {})
        film = _film(payload.get("film") or {})
        params["duration"] = film["duration"]
        params["sync"] = film["sync"]
        params["beats"] = payload.get("beats") or []
        params["alpha"] = bool(film["alpha"] and film["format"] in {"webm", "prores", "png"})
        if params.get("svg_rel"):
            params["svg_path"] = str(resolve_rel(params["svg_rel"]))
        class_name = class_for(params)
        scene_path = repo_root() / "backend" / "scenes" / filename
        stem = f"{scene}-{time.strftime('%Y%m%d-%H%M%S')}-{job['id']}"
        master = motion_dir() / f"{stem}.mp4"
        self._manimgx(job["id"], scene_path, class_name, params, film, master)
        final = self._finish(master, film, stem)
        audio_rel = payload.get("audio_rel")
        if audio_rel and final.suffix == ".mp4":
            final = _mux(final, resolve_rel(audio_rel))
        self._remember(job, final, "manimgx")

    def _render_code(self, job: dict, code: str) -> None:
        class_name = check_code(code)
        film = _film(job["payload"].get("film") or {})
        folder = motion_dir() / "jobs" / job["id"]
        folder.mkdir(parents=True, exist_ok=True)
        scene_path = folder / "scene.py"
        scene_path.write_text(code)
        stem = f"described-{time.strftime('%Y%m%d-%H%M%S')}-{job['id']}"
        master = motion_dir() / f"{stem}.mp4"
        self._manimgx(
            job["id"],
            scene_path,
            class_name,
            {
                "duration": film["duration"],
                "alpha": bool(film["alpha"] and film["format"] in {"webm", "prores", "png"}),
            },
            film,
            master,
        )
        final = self._finish(master, film, stem)
        self._remember(job, final, "manimgx")

    def _manimgx(self, job_id: str, scene_path: Path, class_name: str, params: dict, film: dict, dest: Path) -> None:
        width, height = _size(film)
        fps = film["fps"]
        preset = "ultrafast" if film["quick"] or film["quality"] == "draft" else "veryfast"
        timeout = _timeout(width, height, fps, film["duration"])
        cmd = [
            manimgx_bin(),
            "render",
            str(scene_path),
            class_name,
            "-r",
            f"{width}x{height}",
            "--fps",
            str(fps),
            "--preset",
            preset,
            "--crf",
            "20",
            "-o",
            str(dest),
        ]
        env = os.environ.copy()
        env["MOTION_PARAMS"] = json.dumps(params)
        self._log(job_id, " ".join(cmd))
        log_path = motion_dir() / "jobs" / job_id / "log.txt"
        with log_path.open("a") as log:
            proc = subprocess.Popen(
                cmd,
                stdout=log,
                stderr=subprocess.STDOUT,
                env=env,
                cwd=str(repo_root()),
                text=True,
            )
            try:
                code = proc.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=15)
                log.write("\nTimed out. Try Quick look, or a smaller size.\n")
                code = 124
        if not dest.exists() or dest.stat().st_size < 64:
            tail = log_path.read_text(errors="replace")[-900:]
            raise RuntimeError(tail or f"manimgx exited {code}")
        if code not in (0,):
            self._log(job_id, f"manimgx exited {code}; the file is still here, so it is kept.")

    def _finish(self, master: Path, film: dict, stem: str) -> Path:
        fmt = film["format"]
        if fmt == "mp4":
            return master
        ext = {"prores": ".mov", "webm": ".webm", "gif": ".gif", "png": ".zip"}[fmt]
        dest = motion_dir() / f"{stem}{ext}"
        return export_media.transcode(master, dest, fmt, film["alpha"])

    def _lens(self, job: dict) -> None:
        payload = job["payload"]
        src = resolve_rel(payload["source"])
        film = _film(payload.get("film") or {})
        stem = f"lens-{time.strftime('%Y%m%d-%H%M%S')}-{job['id']}"
        master = motion_dir() / f"{stem}.mp4"
        meta = lens_pass.render(
            src,
            master,
            cut=str(payload.get("cut") or "half"),
            beats=payload.get("beats") or [],
        )
        job["engine"] = meta["label"]
        job["message"] = meta["label"]
        final = self._finish(master, {**film, "format": film["format"]}, stem) if film["format"] != "mp4" else master
        self._remember(job, final, meta["engine"])

    def _export(self, job: dict) -> None:
        payload = job["payload"]
        src = resolve_rel(payload["source"])
        film = _film(payload.get("film") or {})
        stem = f"export-{src.stem}-{job['id']}"
        if film["format"] == "mp4" and not film["alpha"]:
            dest = motion_dir() / f"{stem}.mp4"
            shutil.copy2(src, dest)
        else:
            ext = {"mp4": ".mp4", "prores": ".mov", "webm": ".webm", "gif": ".gif", "png": ".zip"}[film["format"]]
            dest = export_media.transcode(src, motion_dir() / f"{stem}{ext}", film["format"], film["alpha"])
        self._remember(job, dest, "ffmpeg")

    def _remember(self, job: dict, path: Path, engine: str) -> None:
        rel = _rel(path)
        job["engine"] = job.get("engine") or engine
        job["outputs"].append(
            {
                "rel": rel,
                "url": "/api/library/" + rel,
                "format": path.suffix.lower().lstrip("."),
                "bytes": path.stat().st_size,
                "name": path.name,
            }
        )


def _film(raw: dict) -> dict:
    aspect = raw.get("aspect") if raw.get("aspect") in SIZES else "16:9"
    quality = raw.get("quality") if raw.get("quality") in SIZES["16:9"] else "1080p"
    try:
        fps = int(raw.get("fps") or 24)
    except (TypeError, ValueError):
        fps = 24
    try:
        duration = float(raw.get("duration") or 5)
    except (TypeError, ValueError):
        duration = 5
    fmt = raw.get("format") if raw.get("format") in {"mp4", "prores", "webm", "gif", "png"} else "mp4"
    sync = raw.get("sync") if raw.get("sync") in {"off", "beat", "bar"} else "off"
    quick = bool(raw.get("quick"))
    if quick:
        quality = "draft"
        fps = 12
        duration = min(duration, 3)
        fmt = "mp4"
    return {
        "aspect": aspect,
        "quality": quality,
        "fps": min(60, max(8, fps)),
        "duration": min(20.0, max(1.0, duration)),
        "format": fmt,
        "alpha": bool(raw.get("alpha")),
        "sync": sync,
        "quick": quick,
    }


def _size(film: dict) -> tuple[int, int]:
    return SIZES[film["aspect"]][film["quality"]]


def _timeout(width: int, height: int, fps: int, duration: float) -> int:
    estimate = int(width * height * fps * duration / 160000)
    return min(2700, max(180, estimate))


def _mux(video: Path, audio: Path) -> Path:
    dest = video.with_name(video.stem + "-sound.mp4")
    proc = subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(video),
            "-i",
            str(audio),
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-shortest",
            str(dest),
        ],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0 or not dest.exists():
        return video
    return dest


def library() -> list[dict]:
    root = motion_dir().resolve()
    exts = {".mp4", ".mov", ".webm", ".gif", ".zip"}
    found = []
    for path in root.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in exts:
            continue
        if "jobs" in path.relative_to(root).parts or "inbox" in path.relative_to(root).parts:
            continue
        rel = str(path.relative_to(root))
        poster = path.with_name(path.stem + ".storyboard.png")
        found.append(
            {
                "rel": rel,
                "name": path.name,
                "url": "/api/library/" + rel,
                "poster": ("/api/library/" + str(poster.relative_to(root))) if poster.exists() else None,
                "bytes": path.stat().st_size,
                "mtime": path.stat().st_mtime,
            }
        )
    found.sort(key=lambda item: item["mtime"], reverse=True)
    return found[:80]


def send_to_mosh(rel: str) -> dict:
    src = resolve_rel(rel)
    dest = media_dir() / src.name
    shutil.copy2(src, dest)
    return {"dest": str(dest), "name": dest.name}


STORE = Store()
