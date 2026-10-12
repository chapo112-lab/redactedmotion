"""A cloud of dots on a sphere, torus, helix, or disk."""

from __future__ import annotations

import sys
from pathlib import Path

import manimgx as m
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from backend import geom  # noqa: E402
from backend.scenes import common  # noqa: E402

common.apply(m)


class Dots(m.ThreeDScene):
    def construct(self) -> None:
        shape = str(common.params().get("shape") or "sphere")
        count = int(common.params().get("count") or 900)
        pts = geom.dot_cloud(shape, count)
        z = pts[:, 2]
        span = float(np.ptp(z)) or 1.0
        mix = (z - float(z.min())) / span
        c1 = np.array(common.ink(m).to_rgba())
        c2 = np.array(common.ink(m, "color2", "#FFFFFF").to_rgba())
        rgbas = c1[None, :] * (1 - mix)[:, None] + c2[None, :] * mix[:, None]
        cloud = m.PMobject(stroke_width=max(1.5, common.stroke() * 1.4))
        cloud.add_points(pts, rgbas=rgbas)
        rate = common.speed()

        def spin(mob, dt):
            mob.rotate(rate * 0.55 * dt * m.PI, axis=m.UP)

        cloud.add_updater(spin)
        self.set_camera_orientation(phi=68 * m.DEGREES, theta=-40 * m.DEGREES, zoom=0.9)
        label = common.caption(m, shape.upper())
        self.add_fixed_in_frame_mobjects(label)
        self.add(cloud)
        self.begin_ambient_camera_rotation(rate=0.12 * rate)
        common.hold_or_lock(self, m, common.duration())
