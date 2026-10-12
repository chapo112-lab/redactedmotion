"""Beat and bar times from a WAV or MP3, via librosa."""

from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

import librosa
import numpy as np
import soundfile as sf


def detect(path: Path) -> dict:
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"No audio at {path}")
    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp) / "track.wav"
        proc = subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-i",
                str(path),
                "-ac",
                "1",
                "-ar",
                "22050",
                str(wav),
            ],
            capture_output=True,
            text=True,
        )
        if proc.returncode != 0 or not wav.exists():
            tail = (proc.stderr or "")[-400:]
            raise RuntimeError(f"Could not read that audio. {tail}")
        samples, rate = sf.read(wav, always_2d=False)
    samples = np.asarray(samples, dtype=np.float32)
    if samples.ndim > 1:
        samples = samples.mean(axis=1)
    if samples.size < rate // 4:
        raise RuntimeError("That clip is too short to find a beat.")
    tempo, beats = librosa.beat.beat_track(y=samples, sr=rate, units="time")
    bpm = float(np.atleast_1d(tempo)[0])
    times = [round(float(b), 4) for b in np.atleast_1d(beats) if np.isfinite(b)]
    # Sparse clicks (and some dry percussion) leave beat_track with nothing.
    # Onsets still land on the hits, which is what the cards lock to.
    if bpm < 1 or len(times) < 2:
        onsets = librosa.onset.onset_detect(y=samples, sr=rate, units="time")
        times = [round(float(b), 4) for b in np.atleast_1d(onsets) if np.isfinite(b)]
        if len(times) >= 2:
            gaps = np.diff(times)
            gaps = gaps[(gaps > 0.18) & (gaps < 2.2)]
            if gaps.size:
                bpm = 60.0 / float(np.median(gaps))
    bars = times[::4]
    wave = _wave(samples, 160)
    return {
        "bpm": round(bpm, 1),
        "beats": times,
        "bars": bars,
        "duration": round(float(len(samples) / rate), 3),
        "wave": wave,
        "name": path.name,
    }


def _wave(samples: np.ndarray, buckets: int) -> list[float]:
    if samples.size == 0:
        return [0.0] * buckets
    edges = np.linspace(0, samples.size, buckets + 1).astype(int)
    peaks = []
    for start, end in zip(edges[:-1], edges[1:]):
        chunk = samples[start:end]
        peaks.append(float(np.max(np.abs(chunk))) if chunk.size else 0.0)
    peak = max(peaks) or 1.0
    return [round(p / peak, 4) for p in peaks]
