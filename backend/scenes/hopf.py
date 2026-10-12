"""Linked circles from the Hopf fibration."""

from __future__ import annotations

import sys
from pathlib import Path

import manimgx as m

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from backend import geom  # noqa: E402
from backend.scenes import common  # noqa: E402

common.apply(m)


class Hopf(m.ThreeDScene):
    def construct(self) -> None:
        rings = int(common.params().get("rings") or 16)
        fibers = geom.hopf_fibers(rings)
        if not fibers:
            raise RuntimeError("Hopf fibers came out empty. Lower the ring count and try again.")
        color = common.ink(m)
        other = common.ink(m, "color2", "#FFFFFF")
        width = common.stroke()
        group = m.VGroup()
        thetas = [theta for theta, _fiber in fibers]
        low, high = min(thetas), max(thetas)
        span = max(1e-6, high - low)
        for theta, pts in fibers:
            shade = m.interpolate_color(color, other, (theta - low) / span)
            wire = m.VMobject(color=shade, stroke_width=width, fill_opacity=0)
            wire.set_points_as_corners(pts)
            group.add(wire)
        self.set_camera_orientation(phi=70 * m.DEGREES, theta=-35 * m.DEGREES, zoom=0.82)
        label = common.caption(m, "HOPF")
        self.add_fixed_in_frame_mobjects(label)
        self.begin_ambient_camera_rotation(rate=0.24 * common.speed())
        self.play(m.FadeIn(group), run_time=0.45)
        remain = max(0.4, common.duration() - 0.45)
        marks = [b - 0.45 for b in common.sync_marks() if b > 0.5]
        if not marks:
            self.wait(remain)
            return
        elapsed = 0.0
        for beat in marks:
            if beat > remain:
                break
            gap = beat - elapsed
            if gap > 0.02:
                self.wait(gap)
                elapsed = beat
            elapsed += common.flash_lock(self, m, 0.1)
        if elapsed < remain:
            self.wait(remain - elapsed)
        del saved
