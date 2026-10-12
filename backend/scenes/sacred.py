"""Sacred wireframes: Metatron, merkaba, tesseract, torus knot."""

from __future__ import annotations

import sys
from pathlib import Path

import manimgx as m
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from backend import geom  # noqa: E402
from backend.scenes import common  # noqa: E402

common.apply(m)


def _line(a, b, color, width):
    return m.Line(
        [float(a[0]), float(a[1]), float(a[2]) if len(a) > 2 else 0.0],
        [float(b[0]), float(b[1]), float(b[2]) if len(b) > 2 else 0.0],
        color=color,
        stroke_width=width,
    )


def _metatron():
    color = common.ink(m)
    width = common.stroke()
    centers, lines = geom.metatron(1.02)
    group = m.VGroup()
    for (x0, y0), (x1, y1) in lines:
        group.add(
            m.Line(
                [x0, y0, 0],
                [x1, y1, 0],
                color=color,
                stroke_width=max(0.6, width * 0.45),
            )
        )
    for x, y in centers:
        group.add(
            m.Circle(radius=1.02, color=color, stroke_width=width, fill_opacity=0).move_to(
                [x, y, 0]
            )
        )
    return group


def _merkaba():
    color = common.ink(m)
    other = common.ink(m, "color2", "#F2F2F2")
    width = common.stroke()
    group = m.VGroup()
    upper = m.VGroup()
    lower = m.VGroup()
    for a, b in geom.tetra_edges(1.0):
        upper.add(_line(a, b, color, width))
    for a, b in geom.tetra_edges(-1.0):
        lower.add(_line(a, b, other, width))
    group.add(upper, lower)
    return group, upper, lower


def _tesseract():
    color = common.ink(m)
    width = common.stroke()
    projected, edges = geom.tesseract_projection(0.0)
    lines = []
    group = m.VGroup()
    for i, j in edges:
        line = _line(projected[i], projected[j], color, width)
        lines.append(line)
        group.add(line)
    angle = {"v": 0.0}
    rate = common.speed()

    def turn(_mob, dt):
        angle["v"] += rate * 0.9 * dt
        proj, _edges = geom.tesseract_projection(angle["v"])
        for line, (i, j) in zip(lines, edges):
            line.put_start_and_end_on(proj[i], proj[j])

    group.add_updater(turn)
    return group


def _torus():
    color = common.ink(m)
    cage_color = common.ink(m, "color2", "#F2F2F2")
    width = common.stroke()
    p = params_int("p", 2)
    q = params_int("q", 3)
    group = m.VGroup()
    for curve in geom.torus_cage(8):
        wire = m.VMobject(
            color=cage_color,
            stroke_width=max(0.6, width * 0.4),
            stroke_opacity=0.28,
            fill_opacity=0,
        )
        wire.set_points_as_corners(curve)
        group.add(wire)
    knot_pts = geom.torus_knot(p, q)
    knot = m.VMobject(color=color, stroke_width=width + 0.6, fill_opacity=0)
    knot.set_points_as_corners(knot_pts)
    group.add(knot)
    return group


def params_int(key: str, default: int) -> int:
    try:
        return int(common.params().get(key) or default)
    except (TypeError, ValueError):
        return default


class SacredFlat(m.Scene):
    def construct(self) -> None:
        group = _metatron()
        label = common.caption(m, "METATRON")
        self.add(group, label)
        rate = common.speed()

        def spin(mob, dt):
            mob.rotate(rate * 0.55 * dt * m.PI, about_point=m.ORIGIN)

        group.add_updater(spin)
        common.hold_or_lock(self, m, common.duration())


class SacredSolid(m.ThreeDScene):
    def construct(self) -> None:
        figure = str(common.params().get("figure") or "merkaba")
        self.set_camera_orientation(phi=68 * m.DEGREES, theta=-42 * m.DEGREES, zoom=0.86)
        names = {"merkaba": "MERKABA", "tesseract": "TESSERACT", "torus": "TORUS KNOT"}
        label = common.caption(m, names.get(figure, "WIRE"))
        self.add_fixed_in_frame_mobjects(label)
        extra = []
        if figure == "tesseract":
            group = _tesseract()
        elif figure == "torus":
            group = _torus()
        else:
            group, upper, lower = _merkaba()
            rate = common.speed()

            def counter(_mob, dt, upper=upper, lower=lower, rate=rate):
                upper.rotate(rate * 0.45 * dt * m.PI, axis=m.OUT)
                lower.rotate(-rate * 0.45 * dt * m.PI, axis=m.OUT)

            extra.append(counter)
        self.add(group)
        for fn in extra:
            group.add_updater(fn)
        self.begin_ambient_camera_rotation(rate=0.28 * common.speed())
        common.hold_or_lock(self, m, common.duration())
