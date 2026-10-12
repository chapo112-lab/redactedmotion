"""Which engines are actually available on this machine."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path

from backend.llm_scene import llm_ready
from backend.paths import media_dir, motion_dir, repo_root


def _manimgx_version() -> str:
    from backend.paths import manimgx_bin

    binary = manimgx_bin()
    try:
        proc = subprocess.run([binary, "--version"], capture_output=True, text=True, timeout=20)
    except (OSError, subprocess.TimeoutExpired):
        return "missing"
    text = (proc.stdout or proc.stderr or "").strip()
    return text or "unknown"


def _ff_tracking_binary() -> Path | None:
    candidates = []
    override = os.environ.get("FF_TRACKING_LENS")
    if override:
        candidates.append(Path(override))
    home = Path.home() / ".local" / "share" / "redacted-motion"
    candidates.append(home / "ff-tracking-vulkan" / "target" / "release" / "lens")
    candidates.append(home / "ff-tracking" / "target" / "release" / "lens")
    candidates.append(Path("/tmp/ff-tracking-linux/target/release/lens"))
    for path in candidates:
        if path.is_file() and os.access(path, os.X_OK):
            return path
    return None


def _note_file() -> dict:
    path = Path.home() / ".local" / "share" / "redacted-motion" / "engine.json"
    if not path.exists():
        path = repo_root() / ".engine.json"
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text())
    except json.JSONDecodeError:
        return {}


def status() -> dict:
    binary = _ff_tracking_binary()
    saved = _note_file()
    if binary:
        lens = {
            "id": "ff-tracking",
            "label": saved.get("label") or "ff-tracking binary present",
            "note": saved.get("note")
            or (
                "The ff-tracking binary is built. Its lens still films its own glyph HUD, "
                "so a clip you point at the Tracker card uses the OpenCV lens. "
                "Render ff-tracking film runs the upstream picture."
            ),
            "binary": str(binary),
            "point_at_video": "opencv-ffmpeg",
        }
    else:
        lens = {
            "id": "opencv-ffmpeg",
            "label": "OpenCV tracker + ffmpeg lens",
            "note": saved.get("note")
            or (
                "ff-tracking ships Skia Metal for every non-Windows target, so a stock "
                "build does not run on Linux. This studio uses the OpenCV + ffmpeg lens: "
                "twelve looks, tracker brackets, a lock, tear, and a leaning camera."
            ),
            "binary": None,
            "point_at_video": "opencv-ffmpeg",
        }
    return {
        "manimgx": _manimgx_version(),
        "ffmpeg": shutil.which("ffmpeg") or "",
        "lens": lens,
        "llm": llm_ready(),
        "motion_dir": str(motion_dir()),
        "media_dir": str(media_dir()),
    }
