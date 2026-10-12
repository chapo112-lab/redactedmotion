"""The Lorenz attractor, one growing stroke."""

from __future__ import annotations

import sys
from pathlib import Path

import manimgx as m

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from backend import geom  # noqa: E402
from backend.scenes import common  # noqa: E402

common.apply(m)


class Lorenz(m.ThreeDScene):
    def construct(self) -> None:
        p = common.params()
        sigma = float(p.get("sigma") or 10)
        rho = float(p.get("rho") or 28)
        beta = float(p.get("beta") or 8 / 3)
        pts = geom.lorenz_points(sigma, rho, beta)
        color = common.ink(m)
        curve = m.VMobject(color=color, stroke_width=common.stroke(), fill_opacity=0)
        curve.set_points_as_corners(pts[:2])
        tracker = m.ValueTracker(0.01)

        def reveal(mob):
            u = min(1.0, max(0.01, float(tracker.get_value())))
            count = max(2, int(u * (len(pts) - 1)))
            mob.set_points_as_corners(pts[:count])

        curve.add_updater(reveal)
        self.set_camera_orientation(phi=72 * m.DEGREES, theta=-50 * m.DEGREES, zoom=0.9)
        label = common.caption(m, "LORENZ")
        self.add_fixed_in_frame_mobjects(label)
        self.add(curve)
        self.begin_ambient_camera_rotation(rate=0.22 * common.speed())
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
            self.play(tracker.animate.set_value(target), run_time=0.1, rate_func=m.linear)
            elapsed += 0.1
            elapsed += common.flash_lock(self, m, 0.1)
            if elapsed >= dur:
                return
        if float(tracker.get_value()) < 1:
            remain = max(0.2, dur - elapsed)
            self.play(tracker.animate.set_value(1), run_time=remain, rate_func=m.linear)
        elif elapsed < dur:
            self.wait(dur - elapsed)
