#!/usr/bin/env python3
"""Tiny renders of every gallery scene. Prints OK or the error. Does not stop early."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = Path("/tmp/motion-smoke")
OUT.mkdir(exist_ok=True)
MANIM = ROOT / ".venv" / "bin" / "manimgx"

CASES = [
    ("sacred", "sacred.py", "SacredFlat", {"figure": "metatron", "duration": 1.2}),
    ("merkaba", "sacred.py", "SacredSolid", {"figure": "merkaba", "duration": 1.2}),
    ("lorenz", "lorenz.py", "Lorenz", {"duration": 1.2}),
    ("hopf", "hopf.py", "Hopf", {"rings": 10, "duration": 1.2}),
    ("fourier", "fourier.py", "Fourier", {"text": "redacted", "arrows": 12, "duration": 1.4}),
    ("dots", "dots.py", "Dots", {"shape": "sphere", "count": 400, "duration": 1.2}),
    ("helicoid", "helicoid.py", "Helicoid", {"duration": 1.2}),
    ("kinetic", "kinetic.py", "Kinetic", {"text": "RED", "duration": 1.4, "size": 72}),
]


def main() -> int:
    failed = 0
    for name, filename, cls, params in CASES:
        params = {"color": "#C6FF4A", "stroke": 2, "speed": 0.8, "sync": "off", **params}
        dest = OUT / f"{name}.mp4"
        env = os.environ.copy()
        env["MOTION_PARAMS"] = json.dumps(params)
        cmd = [
            str(MANIM),
            "render",
            str(ROOT / "backend" / "scenes" / filename),
            cls,
            "-r",
            "480x270",
            "--fps",
            "8",
            "--preset",
            "ultrafast",
            "-o",
            str(dest),
        ]
        proc = subprocess.run(cmd, env=env, cwd=ROOT, capture_output=True, text=True)
        ok = dest.exists() and dest.stat().st_size > 64
        print(f"{'OK' if ok else 'FAIL'} {name} exit={proc.returncode} bytes={dest.stat().st_size if dest.exists() else 0}")
        if not ok:
            failed += 1
            tail = (proc.stdout or "") + "\n" + (proc.stderr or "")
            print(tail[-1500:])
        else:
            frame = OUT / f"{name}.png"
            subprocess.run(
                ["ffmpeg", "-y", "-i", str(dest), "-vf", "select=eq(n\\,6)", "-frames:v", "1", str(frame)],
                capture_output=True,
            )
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
