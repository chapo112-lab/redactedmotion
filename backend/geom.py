"""Wireframe math for the gallery. No ManimGX here, so it can be checked on its own."""

from __future__ import annotations

import numpy as np


def metatron(radius: float = 1.0) -> tuple[list[tuple[float, float]], list[tuple[tuple[float, float], tuple[float, float]]]]:
    """13 circle centers and every line between them (Metatron's cube)."""
    centers: list[tuple[float, float]] = [(0.0, 0.0)]
    for ring in (1.0, 2.0):
        for k in range(6):
            angle = k * np.pi / 3.0
            centers.append((radius * ring * np.cos(angle), radius * ring * np.sin(angle)))
    lines = []
    for i in range(len(centers)):
        for j in range(i + 1, len(centers)):
            lines.append((centers[i], centers[j]))
    return centers, lines


def tetra_edges(sign: float = 1.0, scale: float = 1.85) -> list[tuple[np.ndarray, np.ndarray]]:
    verts = np.array(
        [[1.0, 1.0, 1.0], [1.0, -1.0, -1.0], [-1.0, 1.0, -1.0], [-1.0, -1.0, 1.0]],
        dtype=float,
    )
    verts = verts / np.linalg.norm(verts[0]) * scale * sign
    edges = []
    for i in range(4):
        for j in range(i + 1, 4):
            edges.append((verts[i], verts[j]))
    return edges


def tesseract_projection(angle: float, scale: float = 1.35) -> tuple[np.ndarray, list[tuple[int, int]]]:
    """16 vertices of the hypercube, rotated in two planes, dropped into 3D."""
    verts4 = []
    for i in range(16):
        verts4.append(
            [
                1.0 if i & 1 else -1.0,
                1.0 if i & 2 else -1.0,
                1.0 if i & 4 else -1.0,
                1.0 if i & 8 else -1.0,
            ]
        )
    edges = []
    for i in range(16):
        for bit in range(4):
            j = i ^ (1 << bit)
            if i < j:
                edges.append((i, j))
    c, s = np.cos(angle), np.sin(angle)
    projected = []
    for x, y, z, w in verts4:
        x2 = c * x - s * w
        w2 = s * x + c * w
        y2 = c * y - s * z
        z2 = s * y + c * z
        depth = 3.5
        factor = depth / (depth - w2)
        projected.append([x2 * factor * scale, y2 * factor * scale, z2 * factor * scale])
    return np.array(projected, dtype=float), edges


def torus_knot(p: int = 2, q: int = 3, n: int = 400) -> np.ndarray:
    p = int(np.clip(p, 1, 8))
    q = int(np.clip(q, 1, 12))
    radius, tube = 1.85, 0.58
    t = np.linspace(0, 2 * np.pi, n, endpoint=True)
    x = (radius + tube * np.cos(q * t)) * np.cos(p * t)
    y = (radius + tube * np.cos(q * t)) * np.sin(p * t)
    z = tube * np.sin(q * t)
    return np.stack([x, y, z], axis=1)


def torus_cage(n: int = 8) -> list[np.ndarray]:
    radius, tube = 1.85, 0.58
    curves = []
    samples = np.linspace(0, 2 * np.pi, 64, endpoint=True)
    for v in np.linspace(0, 2 * np.pi, n, endpoint=False):
        curves.append(
            np.stack(
                [
                    (radius + tube * np.cos(v)) * np.cos(samples),
                    (radius + tube * np.cos(v)) * np.sin(samples),
                    np.full_like(samples, tube * np.sin(v)),
                ],
                axis=1,
            )
        )
    for u in np.linspace(0, 2 * np.pi, n, endpoint=False):
        vs = np.linspace(0, 2 * np.pi, 32, endpoint=True)
        curves.append(
            np.stack(
                [
                    (radius + tube * np.cos(vs)) * np.cos(u),
                    (radius + tube * np.cos(vs)) * np.sin(u),
                    tube * np.sin(vs),
                ],
                axis=1,
            )
        )
    return curves


def lorenz_points(
    sigma: float = 10.0,
    rho: float = 28.0,
    beta: float = 8.0 / 3.0,
    n: int = 6000,
) -> np.ndarray:
    dt = 0.006
    pts = np.zeros((n, 3), dtype=float)
    x, y, z = 0.1, 0.0, 0.0
    for i in range(n):
        dx = sigma * (y - x)
        dy = x * (rho - z) - y
        dz = x * y - beta * z
        x, y, z = x + dx * dt, y + dy * dt, z + dz * dt
        pts[i] = (x, y, z)
    pts = pts[400:]
    pts = pts[::3]
    pts = pts - pts.mean(axis=0)
    peak = float(np.max(np.abs(pts))) or 1.0
    return pts * (2.55 / peak)


def _hopf_fiber(theta: float, phi: float, samples: int = 64) -> np.ndarray | None:
    eta = theta / 2.0
    pts = []
    for psi in np.linspace(0, 2 * np.pi, samples, endpoint=False):
        z1 = np.sin(eta) * np.exp(1j * (psi + phi))
        z2 = np.cos(eta) * np.exp(1j * psi)
        x, y, z, w = z1.real, z1.imag, z2.real, z2.imag
        denom = 1.0 - w
        if denom < 0.22:
            continue
        pts.append((x / denom, y / denom, z / denom))
    if len(pts) < samples * 0.75:
        return None
    arr = np.array(pts, dtype=float)
    return np.vstack([arr, arr[:1]])


def hopf_fibers(n_rings: int = 16) -> list[tuple[float, np.ndarray]]:
    n_rings = int(np.clip(n_rings, 6, 36))
    bands = max(3, int(round(np.sqrt(n_rings))))
    thetas = np.linspace(0.45, np.pi - 0.45, bands)
    per = max(3, int(np.ceil(n_rings / bands)))
    fibers: list[tuple[float, np.ndarray]] = []
    for i, theta in enumerate(thetas):
        for j in range(per):
            phi = 2 * np.pi * (j + 0.37 * i) / per
            fiber = _hopf_fiber(float(theta), float(phi))
            if fiber is None:
                continue
            fibers.append((float(theta), fiber))
            if len(fibers) >= n_rings:
                break
        if len(fibers) >= n_rings:
            break
    if not fibers:
        return []
    stacked = np.vstack([fiber for _, fiber in fibers])
    center = np.median(stacked, axis=0)
    shifted = [(theta, fiber - center) for theta, fiber in fibers]
    radii = np.linalg.norm(np.vstack([fiber for _, fiber in shifted]), axis=1)
    peak = float(np.percentile(radii, 92)) or 1.0
    gain = 2.45 / peak
    return [(theta, fiber * gain) for theta, fiber in shifted]


def associate_point(u: float, v: float, t: float) -> np.ndarray:
    ct, st = np.cos(t), np.sin(t)
    x = ct * np.sinh(v) * np.sin(u) + st * np.cosh(v) * np.cos(u)
    y = -ct * np.sinh(v) * np.cos(u) + st * np.cosh(v) * np.sin(u)
    z = ct * u + st * v
    return np.array([x, y, z], dtype=float)


def helicoid_wires(t: float, scale: float = 0.7) -> list[np.ndarray]:
    """Wireframe of the helicoid–catenoid family. t=0 helicoid, t=pi/2 catenoid."""
    us = np.linspace(-np.pi, np.pi, 40)
    vs = np.linspace(-1.05, 1.05, 9)
    curves: list[np.ndarray] = []
    for v in vs:
        curves.append(np.array([associate_point(float(u), float(v), t) for u in us]) * scale)
    for u in us[::4]:
        vv = np.linspace(-1.05, 1.05, 18)
        curves.append(np.array([associate_point(float(u), float(v), t) for v in vv]) * scale)
    return curves


def dot_cloud(shape: str, count: int, seed: int = 3) -> np.ndarray:
    count = int(np.clip(count, 80, 4000))
    rng = np.random.default_rng(seed)
    if shape == "torus":
        u = rng.uniform(0, 2 * np.pi, count)
        v = rng.uniform(0, 2 * np.pi, count)
        radius, tube = 1.7, 0.55
        return np.stack(
            [
                (radius + tube * np.cos(v)) * np.cos(u),
                (radius + tube * np.cos(v)) * np.sin(u),
                tube * np.sin(v),
            ],
            axis=1,
        )
    if shape == "helix":
        t = np.linspace(0, 6 * np.pi, count)
        pts = np.stack([np.cos(t), np.sin(t), np.linspace(-2.2, 2.2, count)], axis=1)
        return pts + rng.normal(0, 0.035, pts.shape)
    if shape == "disk":
        ang = rng.uniform(0, 2 * np.pi, count)
        rad = 2.25 * np.sqrt(rng.uniform(0, 1, count))
        return np.stack(
            [rad * np.cos(ang), rad * np.sin(ang), rng.normal(0, 0.04, count)],
            axis=1,
        )
    vec = rng.normal(size=(count, 3))
    vec /= np.linalg.norm(vec, axis=1, keepdims=True)
    return vec * 2.15
