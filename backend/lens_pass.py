"""Tracker boxes, twelve looks, and a leaning virtual camera.

ff-tracking's lens is a Skia film of its own glyph HUD (Metal on macOS, Vulkan on
Windows). It cannot point at an arbitrary clip. This pass keeps the same ideas —
real coordinates, a lock, a cut through twelve looks, aberration, grain, tear —
and follows the ink in the picture you give it.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import cv2
import numpy as np

LOOKS = [
    "paper",
    "thermal",
    "mono",
    "phosphor",
    "amber",
    "navy",
    "neon",
    "ice",
    "crt",
    "invert",
    "sunset",
    "difference",
]

ENGINE_ID = "opencv-ffmpeg"
ENGINE_LABEL = "OpenCV tracker + ffmpeg lens"


def render(
    src: Path,
    dest: Path,
    cut: str = "half",
    beats: list[float] | None = None,
    max_long_side: int = 1920,
) -> dict:
    src = Path(src)
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    cap = cv2.VideoCapture(str(src))
    if not cap.isOpened():
        raise RuntimeError(f"Could not open {src.name}")
    try:
        fps = float(cap.get(cv2.CAP_PROP_FPS) or 24) or 24
        if fps < 1 or fps > 120:
            fps = 24
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        scale = 1.0
        long_side = max(width, height)
        if long_side > max_long_side:
            scale = max_long_side / long_side
        out_w = max(2, int(width * scale) // 2 * 2)
        out_h = max(2, int(height * scale) // 2 * 2)
        total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        duration = (total / fps) if total else 0
        cuts = _cuts(cut, beats or [], duration if duration else 8)
        writer, err_log = _encoder(dest, out_w, out_h, fps, src)
        focus = np.array([out_w / 2, out_h / 2], dtype=float)
        smooth_boxes: list[tuple[float, float, float, float]] = []
        index = 0
        try:
            while True:
                ok, frame = cap.read()
                if not ok:
                    break
                if scale != 1.0:
                    frame = cv2.resize(frame, (out_w, out_h), interpolation=cv2.INTER_AREA)
                elif frame.shape[1] != out_w or frame.shape[0] != out_h:
                    frame = cv2.resize(frame, (out_w, out_h))
                t = index / fps
                shot = _shot_index(cuts, t)
                look = LOOKS[shot % len(LOOKS)]
                since = t - cuts[min(shot, len(cuts) - 1)]
                lock = since < (2 / fps)
                boxes = _ink_boxes(frame)
                smooth_boxes = _smooth(smooth_boxes, boxes)
                if smooth_boxes:
                    primary = smooth_boxes[0]
                    target = np.array([primary[0] + primary[2] / 2, primary[1] + primary[3] / 2])
                    focus = focus * 0.82 + target * 0.18
                zoom = 1.06 + 0.22 * min(1.0, since / 0.45)
                tilt = 0.035 * ((shot % 5) - 2)
                graded = _grade(frame, look)
                filmed = _camera(graded, focus, zoom, tilt)
                filmed = _aberration(filmed, 3 if lock else 1)
                filmed = _grain(filmed, index)
                if lock:
                    filmed = _tear(filmed, int(focus[1]))
                _draw_hud(filmed, smooth_boxes, look, shot, lock, focus)
                writer.stdin.write(filmed.tobytes())
                index += 1
        finally:
            if writer.stdin:
                writer.stdin.close()
            code = writer.wait(timeout=180)
            err_log.close()
        if code != 0 or not dest.exists():
            detail = ""
            log_path = dest.with_suffix(".ffmpeg.log")
            if log_path.exists():
                detail = log_path.read_text(errors="replace")[-500:]
            raise RuntimeError(f"The lens encoder failed. {detail}")
        return {
            "engine": ENGINE_ID,
            "label": ENGINE_LABEL,
            "frames": index,
            "looks": LOOKS,
            "width": out_w,
            "height": out_h,
            "fps": fps,
        }
    finally:
        cap.release()


def _encoder(dest: Path, width: int, height: int, fps: float, src: Path):
    log_path = dest.with_suffix(".ffmpeg.log")
    err_log = log_path.open("w")
    cmd = [
        "ffmpeg",
        "-y",
        "-loglevel",
        "error",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "bgr24",
        "-s",
        f"{width}x{height}",
        "-r",
        f"{fps:.4f}",
        "-i",
        "pipe:0",
        "-i",
        str(src),
        "-map",
        "0:v:0",
        "-map",
        "1:a:0?",
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-preset",
        "veryfast",
        "-crf",
        "18",
        "-c:a",
        "aac",
        "-shortest",
        str(dest),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=err_log)
    return proc, err_log


def _cuts(mode: str, beats: list[float], duration: float) -> list[float]:
    if mode == "beat" and beats:
        return [0.0] + [b for b in beats if b > 0.04]
    if mode == "bar" and beats:
        bars = [b for b in beats[::4] if b > 0.04]
        return [0.0] + bars if bars else [0.0]
    step = 0.5
    count = max(1, int(duration / step) + 1)
    return [i * step for i in range(count)]


def _shot_index(cuts: list[float], t: float) -> int:
    shot = 0
    for cut in cuts:
        if t + 1e-6 >= cut:
            shot += 1
        else:
            break
    return max(0, shot - 1)


def _ink_boxes(frame: np.ndarray) -> list[tuple[float, float, float, float]]:
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    height, width = gray.shape
    boxes = []
    grid_x, grid_y = 4, 3
    for gy in range(grid_y):
        for gx in range(grid_x):
            x0, x1 = gx * width // grid_x, (gx + 1) * width // grid_x
            y0, y1 = gy * height // grid_y, (gy + 1) * height // grid_y
            cell = gray[y0:y1, x0:x1]
            if float(cell.mean()) < 3:
                continue
            ys, xs = np.nonzero(cell > 28)
            if xs.size < 24:
                continue
            pad_x = max(8.0, float(np.percentile(xs, 96) - np.percentile(xs, 4)) * 0.15)
            pad_y = max(8.0, float(np.percentile(ys, 96) - np.percentile(ys, 4)) * 0.15)
            left = x0 + float(np.percentile(xs, 4)) - pad_x
            top = y0 + float(np.percentile(ys, 4)) - pad_y
            right = x0 + float(np.percentile(xs, 96)) + pad_x
            bottom = y0 + float(np.percentile(ys, 96)) + pad_y
            boxes.append((left, top, max(12.0, right - left), max(12.0, bottom - top)))
    boxes.sort(key=lambda b: b[2] * b[3], reverse=True)
    return boxes[:5]


def _smooth(prev, boxes):
    if not prev:
        return boxes
    used = set()
    merged = []
    for box in boxes:
        cx, cy = box[0] + box[2] / 2, box[1] + box[3] / 2
        best_i, best_d = None, 1e9
        for i, old in enumerate(prev):
            if i in used:
                continue
            ox, oy = old[0] + old[2] / 2, old[1] + old[3] / 2
            dist = (cx - ox) ** 2 + (cy - oy) ** 2
            if dist < best_d:
                best_i, best_d = i, dist
        if best_i is None:
            merged.append(box)
            continue
        used.add(best_i)
        old = prev[best_i]
        merged.append(tuple(old[k] * 0.55 + box[k] * 0.45 for k in range(4)))
    return merged


def _grade(frame: np.ndarray, look: str) -> np.ndarray:
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
    luma = (0.2126 * rgb[:, :, 0] + 0.7152 * rgb[:, :, 1] + 0.0722 * rgb[:, :, 2])[..., None]
    if look == "paper":
        out = 1.0 - rgb
        out[:, :, 0] = np.clip(out[:, :, 0] * 0.98 + 0.03, 0, 1)
        out[:, :, 1] = np.clip(out[:, :, 1] * 0.96 + 0.02, 0, 1)
        out[:, :, 2] = np.clip(out[:, :, 2] * 0.90, 0, 1)
    elif look == "thermal":
        out = _stops(luma[:, :, 0], [(0, 0, 0), (80, 0, 120), (220, 30, 20), (255, 200, 40), (255, 255, 255)])
    elif look == "mono":
        c = np.clip((luma - 0.05) * 1.45, 0, 1)
        out = np.repeat(c, 3, axis=2)
    elif look == "phosphor":
        g = np.clip(luma * 1.2, 0, 1)
        out = np.concatenate([g * 0.15, g, g * 0.08], axis=2)
    elif look == "amber":
        g = np.clip(luma * 1.15, 0, 1)
        out = np.concatenate([g, g * 0.55, g * 0.08], axis=2)
    elif look == "navy":
        g = luma
        out = np.concatenate([g * 0.55, g * 0.8, np.clip(0.06 + g * 0.95, 0, 1)], axis=2)
    elif look == "neon":
        g = luma
        out = np.concatenate([np.clip(g * 1.15, 0, 1), g * 0.15, np.clip(0.04 + g * 1.05, 0, 1)], axis=2)
    elif look == "ice":
        g = luma
        out = np.concatenate([g * 0.7, g * 0.95, np.clip(0.08 + g, 0, 1)], axis=2)
    elif look == "crt":
        g = np.clip(luma * 1.15, 0, 1)
        out = np.concatenate([g * 0.12, g, g * 0.1], axis=2)
        scan = (np.arange(out.shape[0]) % 3 == 0)[:, None, None]
        out = np.where(scan, out * 0.72, out)
    elif look == "invert":
        out = 1.0 - rgb
    elif look == "sunset":
        grad = np.linspace(0, 1, rgb.shape[0])[:, None, None]
        g = luma
        out = np.concatenate(
            [
                np.clip(g * 1.05 + (1 - g) * 0.12 * grad, 0, 1),
                g * (0.35 + 0.25 * (1 - grad)),
                np.clip(g * (0.2 + 0.7 * grad) + 0.03, 0, 1),
            ],
            axis=2,
        )
    else:
        mask = luma > 0.22
        out = np.concatenate(
            [
                np.where(mask, 0.75, 0.0),
                np.where(mask, 1.0, 0.0),
                np.where(mask, 0.25, 0.0),
            ],
            axis=2,
        ).astype(np.float32)
    bgr = cv2.cvtColor(np.clip(out * 255, 0, 255).astype(np.uint8), cv2.COLOR_RGB2BGR)
    yy, xx = np.mgrid[0 : bgr.shape[0], 0 : bgr.shape[1]]
    nx = (xx - bgr.shape[1] / 2) / (bgr.shape[1] / 2)
    ny = (yy - bgr.shape[0] / 2) / (bgr.shape[0] / 2)
    vig = np.clip(1 - 0.42 * (nx * nx + ny * ny), 0, 1)[..., None]
    return np.clip(bgr.astype(np.float32) * vig, 0, 255).astype(np.uint8)


def _stops(luma: np.ndarray, stops: list[tuple[int, int, int]]) -> np.ndarray:
    xs = np.linspace(0, 1, len(stops))
    colors = np.array(stops, dtype=np.float32) / 255.0
    flat = luma.reshape(-1)
    out = np.zeros((flat.size, 3), dtype=np.float32)
    for channel in range(3):
        out[:, channel] = np.interp(flat, xs, colors[:, channel])
    return out.reshape(*luma.shape, 3)


def _camera(frame, focus, zoom, tilt):
    height, width = frame.shape[:2]
    cw, ch = width / zoom, height / zoom
    x0 = float(np.clip(focus[0] - cw / 2, 0, width - cw))
    y0 = float(np.clip(focus[1] - ch / 2, 0, height - ch))
    crop = frame[int(y0) : int(y0 + ch), int(x0) : int(x0 + cw)]
    if crop.size == 0:
        crop = frame
    resized = cv2.resize(crop, (width, height), interpolation=cv2.INTER_LINEAR)
    dx, dy = tilt * width, abs(tilt) * height * 0.35
    src = np.float32([[0, 0], [width, 0], [width, height], [0, height]])
    dst = np.float32(
        [
            [dx, dy],
            [width - dx * 0.35, dy * 0.4],
            [width - dx, height - dy],
            [dx * 0.4, height - dy * 0.5],
        ]
    )
    matrix = cv2.getPerspectiveTransform(src, dst)
    return cv2.warpPerspective(resized, matrix, (width, height), borderMode=cv2.BORDER_REPLICATE)


def _aberration(frame, shift: int):
    if shift <= 0:
        return frame
    out = frame.copy()
    out[:, :, 0] = np.roll(frame[:, :, 0], shift, axis=1)
    out[:, :, 2] = np.roll(frame[:, :, 2], -shift, axis=1)
    return out


def _grain(frame, seed: int):
    rng = np.random.default_rng(seed + 17)
    noise = rng.normal(0, 7, frame.shape[:2]).astype(np.float32)
    return np.clip(frame.astype(np.float32) + noise[..., None], 0, 255).astype(np.uint8)


def _tear(frame, y):
    height = frame.shape[0]
    y0 = int(np.clip(y - 18, 0, height - 8))
    y1 = int(np.clip(y0 + 28, 0, height))
    frame = frame.copy()
    frame[y0:y1] = np.roll(frame[y0:y1], 22, axis=1)
    return frame


def _draw_hud(frame, boxes, look, shot, lock, focus):
    accent = (40, 40, 255) if lock else (80, 255, 120)
    if look in {"paper", "invert"}:
        accent = (40, 40, 220) if lock else (30, 30, 30)
    for i, (x, y, w, h) in enumerate(boxes):
        color = accent if i == 0 else (180, 180, 180)
        _brackets(frame, int(x), int(y), int(w), int(h), color)
        label = f"x:{int(x + w / 2)} y:{int(y + h / 2)}"
        _text(frame, label, (int(x), max(16, int(y) - 8)), look)
        if i:
            ax = int(boxes[i - 1][0] + boxes[i - 1][2] / 2)
            ay = int(boxes[i - 1][1] + boxes[i - 1][3] / 2)
            bx = int(x + w / 2)
            by = int(y + h / 2)
            _dashed(frame, ax, ay, bx, by, color)
    _text(frame, f"{look.upper()}  {shot % 12 + 1:02d}/12", (18, 28), look)
    _text(frame, "OPENCV LENS", (18, frame.shape[0] - 16), look)
    cv2.drawMarker(
        frame,
        (int(focus[0]), int(focus[1])),
        accent,
        markerType=cv2.MARKER_CROSS,
        markerSize=18,
        thickness=1,
        line_type=cv2.LINE_AA,
    )


def _brackets(frame, x, y, w, h, color):
    arm = max(8, min(w, h) // 5)
    pairs = [
        ((x, y), (x + arm, y), (x, y + arm)),
        ((x + w, y), (x + w - arm, y), (x + w, y + arm)),
        ((x, y + h), (x + arm, y + h), (x, y + h - arm)),
        ((x + w, y + h), (x + w - arm, y + h), (x + w, y + h - arm)),
    ]
    for corner, horizontal, vertical in pairs:
        cv2.line(frame, corner, horizontal, color, 1, cv2.LINE_AA)
        cv2.line(frame, corner, vertical, color, 1, cv2.LINE_AA)


def _dashed(frame, x0, y0, x1, y1, color):
    steps = 12
    for i in range(0, steps, 2):
        a = i / steps
        b = (i + 1) / steps
        cv2.line(
            frame,
            (int(x0 + (x1 - x0) * a), int(y0 + (y1 - y0) * a)),
            (int(x0 + (x1 - x0) * b), int(y0 + (y1 - y0) * b)),
            color,
            1,
            cv2.LINE_AA,
        )


def _text(frame, text, org, look):
    light = look in {"paper", "invert"}
    color = (20, 20, 20) if light else (235, 235, 235)
    font = cv2.FONT_HERSHEY_SIMPLEX
    cv2.putText(frame, text, (org[0] + 1, org[1] + 1), font, 0.48, (0, 0, 0), 2, cv2.LINE_AA)
    cv2.putText(frame, text, org, font, 0.48, color, 1, cv2.LINE_AA)
