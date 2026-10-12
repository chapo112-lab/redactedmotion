"""Folders Kevin's films land in."""

from __future__ import annotations

import os
from pathlib import Path


def repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def motion_dir() -> Path:
    raw = os.environ.get("REDACTED_MOTION_DIR")
    path = Path(raw).expanduser() if raw else Path.home() / "Moshes" / "motion"
    path.mkdir(parents=True, exist_ok=True)
    (path / "inbox").mkdir(exist_ok=True)
    (path / "jobs").mkdir(exist_ok=True)
    return path


def media_dir() -> Path:
    """redactedMosh media folder. Override with REDACTED_MOSH_MEDIA."""
    raw = os.environ.get("REDACTED_MOSH_MEDIA")
    path = Path(raw).expanduser() if raw else Path.home() / "Moshes" / "media"
    path.mkdir(parents=True, exist_ok=True)
    return path


def inside(path: Path, root: Path) -> bool:
    try:
        path.resolve().relative_to(root.resolve())
        return True
    except ValueError:
        return False


def manimgx_bin() -> str:
    override = os.environ.get("MANIMGX")
    if override:
        return override
    local = repo_root() / ".venv" / "bin" / "manimgx"
    if local.exists():
        return str(local)
    return "manimgx"
