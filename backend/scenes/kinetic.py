"""Letters that hit on the beat, or on a steady clock."""

from __future__ import annotations

import sys
from pathlib import Path

import manimgx as m

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from backend.scenes import common  # noqa: E402

common.apply(m)


def _glyph(char: str, size: float, color):
    try:
        return m.Text(char, font="JetBrains Mono", font_size=size, color=color)
    except Exception:
        return m.Text(char, font_size=size, color=color)


class Kinetic(m.Scene):
    def construct(self) -> None:
        raw = str(common.params().get("text") or "REDACTED").replace("\n", " ")
        raw = raw[:28] or "REDACTED"
        size = float(common.params().get("size") or 78)
        color = common.ink(m)
        letters = []
        line = m.VGroup()
        for char in raw:
            glyph = _glyph(char if char != " " else " ", size, color)
            line.add(glyph)
            if char != " ":
                letters.append(glyph)
        line.arrange(m.RIGHT, buff=0.06)
        if line.width > 6.5:
            line.scale(6.5 / line.width)
        if line.height > 2.4:
            line.scale(2.4 / line.height)
        label = common.caption(m, "KINETIC")
        self.add(label)
        dur = common.duration()
        marks = common.sync_marks()
        if not marks:
            step = max(0.18, (dur - 0.4) / max(1, len(letters)))
            marks = [0.25 + i * step for i in range(len(letters)) if 0.25 + i * step < dur]
        elapsed = 0.0
        shown = 0
        for beat in marks:
            if elapsed >= dur:
                break
            gap = beat - elapsed
            if gap > 0.02:
                self.wait(min(gap, dur - elapsed))
                elapsed = min(dur, beat)
            if shown < len(letters):
                self.play(m.FadeIn(letters[shown], scale=1.65), run_time=0.1)
                elapsed += 0.1
                shown += 1
            else:
                elapsed += common.flash_lock(self, m, 0.1)
        if shown < len(letters) and elapsed < dur:
            rest = letters[shown:]
            self.play(m.FadeIn(m.VGroup(*rest)), run_time=min(0.3, dur - elapsed))
            elapsed += min(0.3, dur - elapsed)
        if elapsed < dur:
            self.wait(dur - elapsed)
