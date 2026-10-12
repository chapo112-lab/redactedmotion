"""Rotating arrows that draw a word or an SVG outline."""

from __future__ import annotations

import sys
from pathlib import Path

import manimgx as m
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from backend import fourier_path  # noqa: E402
from backend.scenes import common  # noqa: E402

common.apply(m)


class Fourier(m.Scene):
    def construct(self) -> None:
        outline = fourier_path.outline_for(common.params())
        arrows = int(common.params().get("arrows") or 20)
        coeffs = fourier_path.coefficients(outline, arrows)
        color = common.ink(m)
        width = common.stroke()
        ghost = m.VMobject(
            color=color, stroke_width=max(1.0, width * 0.7), stroke_opacity=0.16, fill_opacity=0
        )
        ghost.set_points_as_corners(np.column_stack([outline, np.zeros(len(outline))]))
        label = common.caption(m, "FOURIER")
        tracker = m.ValueTracker(0.0)
        holder = m.VGroup()

        def redraw(_mob):
            u = float(tracker.get_value())
            drawing = _epicycles(u, coeffs, color, width)
            holder.submobjects.clear()
            holder.add(drawing)

        holder.add_updater(redraw)
        self.add(ghost, label, holder)
        dur = common.duration()
        marks = common.sync_marks()
        if not marks:
            self.play(tracker.animate.set_value(1), run_time=dur, rate_func=m.linear)
            return
        elapsed = 0.0
        steps = len(marks)
        for index, beat in enumerate(marks):
            gap = beat - elapsed
            if gap > 0.02:
                self.wait(gap)
                elapsed = beat
            target = (index + 1) / steps
            self.play(tracker.animate.set_value(target), run_time=0.16, rate_func=m.linear)
            elapsed += 0.16
            if elapsed >= dur:
                return
        if float(tracker.get_value()) < 1:
            self.play(
                tracker.animate.set_value(1),
                run_time=max(0.2, dur - elapsed),
                rate_func=m.linear,
            )
        elif elapsed < dur:
            self.wait(dur - elapsed)


def _epicycles(u: float, coeffs, color, width) -> m.VGroup:
    group = m.VGroup()
    _tip, arrows = fourier_path.pen_at(u, coeffs)
    for center, tip, radius in arrows:
        if radius < 0.02:
            continue
        circle = m.Circle(
            radius=radius,
            color=color,
            stroke_width=max(0.8, width * 0.45),
            stroke_opacity=0.55,
            fill_opacity=0,
        )
        circle.move_to([center.real, center.imag, 0])
        group.add(circle)
        group.add(
            m.Line(
                [center.real, center.imag, 0],
                [tip.real, tip.imag, 0],
                color=color,
                stroke_width=max(1.0, width * 0.7),
            )
        )
    samples = max(2, int(8 + 90 * u))
    trace = []
    for step in np.linspace(0, max(u, 1e-4), samples):
        tip, _arrows = fourier_path.pen_at(float(step), coeffs)
        trace.append([tip.real, tip.imag, 0.0])
    path = m.VMobject(color=color, stroke_width=width + 0.4, fill_opacity=0)
    path.set_points_as_corners(trace)
    group.add(path)
    tip, _arrows = fourier_path.pen_at(u, coeffs)
    group.add(m.Dot([tip.real, tip.imag, 0], radius=0.045, color=color))
    return group
