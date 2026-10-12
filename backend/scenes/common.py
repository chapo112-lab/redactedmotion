"""Shared knobs for ManimGX scene files. Read MOTION_PARAMS from the environment."""

from __future__ import annotations

import json
import os


def params() -> dict:
    raw = os.environ.get("MOTION_PARAMS", "")
    if not raw:
        return {}
    data = json.loads(raw)
    return data if isinstance(data, dict) else {}


def apply(m) -> None:
    m.config.background_color = m.BLACK
    m.config.background_opacity = 0.0 if params().get("alpha") else 1.0


def duration() -> float:
    return float(params().get("duration") or 5)


def speed() -> float:
    return float(params().get("speed") or 0.8)


def stroke() -> float:
    return float(params().get("stroke") or 2)


def ink(m, key: str = "color", default: str = "#C6FF4A"):
    return m.ManimColor(str(params().get(key) or default))


def sync_marks() -> list[float]:
    mode = str(params().get("sync") or "off")
    if mode == "off":
        return []
    dur = duration()
    beats = []
    for beat in params().get("beats") or []:
        value = float(beat)
        if 0 <= value < dur - 0.04:
            beats.append(value)
    if mode == "bar":
        beats = beats[::4] or beats
    return beats


def caption(m, text: str, color=None):
    label = m.Text(text, font_size=26, color=color or ink(m))
    label.to_corner(m.UL, buff=0.32)
    return label


def flash_lock(scene, m, run_time: float = 0.12) -> float:
    mark = m.Square(
        side_length=0.42,
        color=m.ManimColor("#FF2D2D"),
        stroke_width=5,
        fill_opacity=0,
    )
    mark.to_corner(m.UR, buff=0.28)
    first = max(0.04, run_time * 0.45)
    second = max(0.04, run_time * 0.55)
    scene.play(m.FadeIn(mark, scale=1.7), run_time=first)
    scene.play(m.FadeOut(mark), run_time=second)
    return first + second


def hold_or_lock(scene, m, dur: float) -> None:
    """Spin is already running via an updater. Flash a red lock on each beat."""
    marks = sync_marks()
    if not marks:
        scene.wait(dur)
        return
    elapsed = 0.0
    for beat in marks:
        gap = beat - elapsed
        if gap > 0.02:
            scene.wait(gap)
            elapsed = beat
        elapsed += flash_lock(scene, m, 0.12)
        if elapsed >= dur:
            return
    if elapsed < dur:
        scene.wait(dur - elapsed)
