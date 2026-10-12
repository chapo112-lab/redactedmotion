"""Turn a word or an SVG into Fourier coefficients for the epicycle scene."""

from __future__ import annotations

import subprocess
from pathlib import Path

import numpy as np


def _font_file() -> Path:
    try:
        found = subprocess.check_output(
            ["fc-match", "-f", "%{file}", "JetBrains Mono"],
            text=True,
        ).strip()
        if found and Path(found).exists() and not found.lower().endswith(".ttc"):
            return Path(found)
    except (OSError, subprocess.CalledProcessError):
        pass
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        "/Library/Fonts/Arial.ttf",
        "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/System/Library/Fonts/Supplemental/Courier New.ttf",
    ]
    for candidate in candidates:
        if Path(candidate).exists():
            return Path(candidate)
    raise FileNotFoundError(
        "No outline font found. Install JetBrains Mono or DejaVu Sans, or drop an SVG."
    )


def _quad(p0, p1, p2, steps: int = 4) -> list[tuple[float, float]]:
    out = []
    for i in range(1, steps + 1):
        t = i / steps
        mt = 1 - t
        out.append(
            (
                mt * mt * p0[0] + 2 * mt * t * p1[0] + t * t * p2[0],
                mt * mt * p0[1] + 2 * mt * t * p1[1] + t * t * p2[1],
            )
        )
    return out


def _cubic(p0, p1, p2, p3, steps: int = 5) -> list[tuple[float, float]]:
    out = []
    for i in range(1, steps + 1):
        t = i / steps
        mt = 1 - t
        out.append(
            (
                mt**3 * p0[0]
                + 3 * mt**2 * t * p1[0]
                + 3 * mt * t**2 * p2[0]
                + t**3 * p3[0],
                mt**3 * p0[1]
                + 3 * mt**2 * t * p1[1]
                + 3 * mt * t**2 * p2[1]
                + t**3 * p3[1],
            )
        )
    return out


def _expand_quadratic(start, args) -> list[tuple[float, float]]:
    pts = [(float(p[0]), float(p[1])) for p in args]
    if not pts:
        return []
    if len(pts) == 1:
        return [pts[0]]
    offs, end = pts[:-1], pts[-1]
    cursor = start
    out: list[tuple[float, float]] = []
    for i, off in enumerate(offs):
        if i < len(offs) - 1:
            nxt = offs[i + 1]
            implied = ((off[0] + nxt[0]) / 2, (off[1] + nxt[1]) / 2)
            out.extend(_quad(cursor, off, implied))
            cursor = implied
        else:
            out.extend(_quad(cursor, off, end))
    return out


def _contours(ops) -> list[list[tuple[float, float]]]:
    contours: list[list[tuple[float, float]]] = []
    current: list[tuple[float, float]] = []
    cursor = (0.0, 0.0)
    start = (0.0, 0.0)
    for op, args in ops:
        if op == "moveTo":
            if len(current) > 2:
                contours.append(current)
            cursor = (float(args[0][0]), float(args[0][1]))
            start = cursor
            current = [cursor]
        elif op == "lineTo":
            cursor = (float(args[0][0]), float(args[0][1]))
            current.append(cursor)
        elif op == "qCurveTo":
            samples = _expand_quadratic(cursor, args)
            current.extend(samples)
            if samples:
                cursor = samples[-1]
        elif op == "curveTo":
            if len(args) >= 3:
                p1 = (float(args[0][0]), float(args[0][1]))
                p2 = (float(args[1][0]), float(args[1][1]))
                p3 = (float(args[2][0]), float(args[2][1]))
                samples = _cubic(cursor, p1, p2, p3)
                current.extend(samples)
                cursor = p3
        elif op == "closePath":
            if current and current[-1] != start:
                current.append(start)
            if len(current) > 2:
                contours.append(current)
            current = []
    if len(current) > 2:
        contours.append(current)
    return contours


def _bridge(a, b, steps: int = 6) -> list[tuple[float, float]]:
    return [
        (
            a[0] + (b[0] - a[0]) * i / steps,
            a[1] + (b[1] - a[1]) * i / steps,
        )
        for i in range(1, steps)
    ]


def _chain(contours: list[list[tuple[float, float]]]) -> list[tuple[float, float]]:
    pts: list[tuple[float, float]] = []
    for contour in contours:
        if len(contour) < 3:
            continue
        if pts:
            pts.extend(_bridge(pts[-1], contour[0]))
        pts.extend(contour)
    if len(pts) > 2:
        pts.extend(_bridge(pts[-1], pts[0], 8))
    return pts


def outline_from_text(text: str) -> np.ndarray:
    from fontTools.pens.recordingPen import RecordingPen
    from fontTools.ttLib import TTFont

    cleaned = "".join(ch for ch in text if ch >= " ")[:48] or "redacted"
    font = TTFont(str(_font_file()))
    glyph_set = font.getGlyphSet()
    cmap = font.getBestCmap() or {}
    pen_x = 0.0
    contours: list[list[tuple[float, float]]] = []
    for char in cleaned:
        name = cmap.get(ord(char))
        if name is None or char == " ":
            pen_x += 280
            continue
        glyph = glyph_set[name]
        recorder = RecordingPen()
        glyph.draw(recorder)
        for contour in _contours(recorder.value):
            contours.append([(x + pen_x, y) for x, y in contour])
        pen_x += float(getattr(glyph, "width", 500)) + 30
    font.close()
    pts = _chain(contours)
    if len(pts) < 8:
        raise ValueError(f"Could not outline {cleaned!r}. Try a plainer word or an SVG.")
    return np.array(pts, dtype=float)


def outline_from_svg(path: Path) -> np.ndarray:
    from svgelements import SVG

    drawing = SVG.parse(str(path))
    chunks: list[list[tuple[float, float]]] = []
    for element in drawing.elements():
        if not hasattr(element, "npoint") or not hasattr(element, "length"):
            continue
        try:
            length = float(element.length())
        except Exception:
            continue
        if length < 1.5:
            continue
        count = int(np.clip(length / 8.0, 10, 100))
        try:
            samples = element.npoint(np.linspace(0, 1, count))
        except Exception:
            continue
        rows = []
        for sample in np.atleast_2d(np.array(samples, dtype=float)):
            if len(sample) < 2:
                continue
            rows.append((float(sample[0]), float(-sample[1])))
        if len(rows) >= 3:
            chunks.append(rows)
    pts = _chain(chunks)
    if len(pts) < 8:
        raise ValueError("That SVG has no outline I can follow. Use a path, not a photo.")
    return np.array(pts, dtype=float)


def normalize(pts: np.ndarray, width: float = 5.4) -> np.ndarray:
    arr = np.asarray(pts, dtype=float)
    arr = arr - arr.mean(axis=0)
    span = float(max(arr[:, 0].max() - arr[:, 0].min(), arr[:, 1].max() - arr[:, 1].min(), 1e-6))
    return arr * (width / span)


def resample(pts: np.ndarray, count: int = 280) -> np.ndarray:
    if len(pts) < 2:
        return pts
    delta = np.diff(pts, axis=0)
    step = np.sqrt((delta * delta).sum(axis=1))
    distance = np.concatenate([[0.0], np.cumsum(step)])
    if distance[-1] < 1e-6:
        return np.repeat(pts[:1], count, axis=0)
    targets = np.linspace(0, distance[-1], count, endpoint=False)
    return np.stack(
        [np.interp(targets, distance, pts[:, 0]), np.interp(targets, distance, pts[:, 1])],
        axis=1,
    )


def coefficients(pts: np.ndarray, arrows: int) -> list[tuple[int, complex]]:
    z = pts[:, 0] + 1j * pts[:, 1]
    z = z - z.mean()
    count = len(z)
    order = int(np.clip(arrows, 4, 40))
    index = np.arange(count)
    found: list[tuple[int, complex]] = []
    for freq in range(-order, order + 1):
        coeff = np.sum(z * np.exp(-2j * np.pi * freq * index / count)) / count
        found.append((freq, complex(coeff)))
    found.sort(key=lambda item: -abs(item[1]))
    return found


def pen_at(u: float, coeffs: list[tuple[int, complex]]) -> tuple[complex, list[tuple[complex, complex, float]]]:
    """Tip position and each arrow as (center, tip, radius), largest first."""
    z = 0j
    arrows = []
    for freq, coeff in coeffs:
        center = z
        tip = z + coeff * np.exp(2j * np.pi * freq * u)
        arrows.append((center, tip, abs(coeff)))
        z = tip
    return z, arrows


def outline_for(params: dict) -> np.ndarray:
    svg_path = params.get("svg_path")
    if svg_path:
        pts = outline_from_svg(Path(svg_path))
    else:
        pts = outline_from_text(str(params.get("text") or "redacted"))
    return resample(normalize(pts), 300)
