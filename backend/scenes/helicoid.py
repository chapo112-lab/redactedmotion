"""A helicoid bends into a catenoid, drawn as wires."""

from __future__ import annotations

import sys
from pathlib import Path

import manimgx as m

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from backend import geom  # noqa: E402
from backend.scenes import common  # noqa: E402

common.apply(m)


class Helicoid(m.ThreeDScene):
    def construct(self) -> None:
        color = common.ink(m)
        width = common.stroke()
        initial = geom.helicoid_wires(0.0)
        wires = []
        group = m.VGroup()
        for pts in initial:
            wire = m.VMobject(color=color, stroke_width=width, fill_opacity=0)
            wire.set_points_as_corners(pts)
            wires.append(wire)
            group.add(wire)
        tracker = m.ValueTracker(0.0)

        def morph(_mob):
            t = float(tracker.get_value()) * (m.PI / 2)
            curves = geom.helicoid_wires(t)
            for wire, pts in zip(wires, curves):
                wire.set_points_as_corners(pts)

        group.add_updater(morph)
        self.set_camera_orientation(phi=70 * m.DEGREES, theta=-50 * m.DEGREES, zoom=0.86)
        label = common.caption(m, "HELICOID")
        self.add_fixed_in_frame_mobjects(label)
        self.add(group)
        self.begin_ambient_camera_rotation(rate=0.26 * common.speed())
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
            self.play(
                tracker.animate.set_value((index + 1) / steps),
                run_time=0.12,
                rate_func=m.linear,
            )
            elapsed += 0.12
            elapsed += common.flash_lock(self, m, 0.1)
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
