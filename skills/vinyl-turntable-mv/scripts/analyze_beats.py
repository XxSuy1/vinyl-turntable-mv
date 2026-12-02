#!/usr/bin/env python3
"""Beat, bar, downbeat phase, and per-bar loudness analyzer (NumPy/SciPy only).

Distilled from a production Blender miniature vinyl turntable MV pipeline.
Produces a structured ``beats.json`` contract for timing stage growth, beat hits,
and seamless loop closure.

Usage:
    python analyze_beats.py input.wav beats.json [--bpm-prior 120] [--min-bpm 60] [--max-bpm 200]
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfiltfilt, stft


def load_mono_audio(audio_path: Path, target_sr: int = 22050) -> tuple[int, np.ndarray]:
    """Load WAV directly via SciPy, falling back to FFmpeg for ID3-tagged/non-PCM audio."""
    try:
        sr, data = wavfile.read(str(audio_path))
        if data.dtype == np.int16:
            x = data.astype(np.float32) / 32768.0
        elif data.dtype == np.int32:
            x = data.astype(np.float32) / 2147483648.0
        elif data.dtype == np.uint8:
            x = (data.astype(np.float32) - 128.0) / 128.0
        else:
            x = data.astype(np.float32)
        mono = x.mean(axis=1) if x.ndim > 1 else x
        return int(sr), mono
    except Exception:
        ffmpeg = shutil.which("ffmpeg")
        if not ffmpeg:
            raise RuntimeError(
                f"Failed to read {audio_path} via scipy.io.wavfile and ffmpeg was not found on PATH."
            )
        cmd = [
            ffmpeg, "-v", "error", "-i", str(audio_path),
            "-f", "s16le", "-ac", "1", "-ar", str(target_sr), "-",
        ]
        raw = subprocess.run(cmd, capture_output=True, check=True).stdout
        mono = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
        return target_sr, mono


def analyze_beats(
    audio_path: Path,
    bpm_prior: float = 120.0,
    min_bpm: float = 60.0,
    max_bpm: float = 200.0,
    beats_per_bar: int = 4,
) -> dict:
    sr, mono = load_mono_audio(audio_path)
    hop, nfft = 512, 2048
    env_fps = sr / hop

    # 1. Log-magnitude spectral flux onset envelope
    _, times, Z = stft(mono, sr, nperseg=nfft, noverlap=nfft - hop, boundary=None, padded=False)
    S = np.log1p(100.0 * np.abs(Z))
    flux = np.maximum(0.0, np.diff(S, axis=1)).sum(axis=0)
    flux = np.concatenate([[0.0], flux])
    flux -= np.convolve(flux, np.ones(16) / 16.0, mode="same")
    flux = np.maximum(flux, 0.0)
    flux /= float(flux.max()) + 1e-9

    # 2. Tempo estimation via log-Gaussian prior weighted autocorrelation
    ac = np.correlate(flux, flux, mode="full")[len(flux) - 1 :]
    lags = np.arange(len(ac))
    bpm_grid = 60.0 * env_fps / np.maximum(lags, 1)
    weight = np.exp(-0.5 * (np.log2(bpm_grid / bpm_prior) / 0.9) ** 2)
    valid = (bpm_grid >= min_bpm) & (bpm_grid <= max_bpm)
    tempo_score = np.where(valid, ac * weight, 0.0)
    lag = int(np.argmax(tempo_score))
    if 1 <= lag < len(tempo_score) - 1:
        a, b, c = tempo_score[lag - 1], tempo_score[lag], tempo_score[lag + 1]
        lag = lag + 0.5 * (a - c) / (a - 2.0 * b + c + 1e-12)
    bpm = float(60.0 * env_fps / max(lag, 1e-6))

    # 3. Dynamic-programming beat tracking (Ellis 2007)
    period = 60.0 * env_fps / bpm
    n = len(flux)
    dp = flux.copy()
    back = np.full(n, -1, dtype=int)
    alpha = 100.0
    for i in range(n):
        lo = max(0, int(i - 2.0 * period))
        hi = int(i - 0.5 * period)
        if hi <= lo:
            continue
        prev = np.arange(lo, hi)
        penalty = -alpha * np.log((i - prev) / period) ** 2
        cand = dp[prev] + penalty
        j = int(np.argmax(cand))
        dp[i] = flux[i] + cand[j]
        back[i] = int(prev[j])

    tail_len = max(1, min(n, int(period)))
    last = int(np.argmax(dp[-tail_len:])) + (n - tail_len)
    beat_idx = []
    while last >= 0:
        beat_idx.append(last)
        last = int(back[last])
    beat_idx = np.array(beat_idx[::-1], dtype=int)
    beat_times = times[beat_idx]

    # 4. Downbeat phase via 150 Hz low-band kick energy + onset accent
    sos = butter(4, min(150.0, 0.45 * sr), btype="low", fs=sr, output="sos")
    low = sosfiltfilt(sos, mono)

    def low_energy(t_arr: np.ndarray, win: float = 0.06) -> np.ndarray:
        i0 = np.clip(((t_arr - win / 2.0) * sr).astype(int), 0, len(low) - 1)
        i1 = np.clip(((t_arr + win / 2.0) * sr).astype(int), 0, len(low) - 1)
        return np.array(
            [np.sqrt(np.mean(low[a:b] ** 2)) if b > a else 0.0 for a, b in zip(i0, i1)],
            dtype=np.float64,
        )

    eb = low_energy(beat_times)
    acc = flux[beat_idx]
    phase_scores = []
    for p in range(beats_per_bar):
        sel = np.arange(p, len(beat_idx), beats_per_bar)
        score = float(eb[sel].mean() + 0.5 * acc[sel].mean()) if len(sel) else 0.0
        phase_scores.append(score)
    phase = int(np.argmax(phase_scores))
    bars = beat_times[phase::beats_per_bar]

    # 5. Per-bar RMS loudness in dB (section/energy map)
    rms_frame = np.sqrt(np.convolve(mono ** 2, np.ones(hop) / hop, mode="same")[::hop])
    bar_rms = []
    for i in range(len(bars) - 1):
        i0 = int(bars[i] * env_fps)
        i1 = max(i0 + 1, int(bars[i + 1] * env_fps))
        bar_rms.append(float(rms_frame[i0:i1].mean()))
    bar_db = (20.0 * np.log10(np.array(bar_rms) + 1e-9)).round(1).tolist() if bar_rms else []

    return {
        "source": audio_path.name,
        "sample_rate": sr,
        "duration": round(len(mono) / sr, 3),
        "bpm": round(bpm, 2),
        "beats_per_bar": beats_per_bar,
        "beat_count": int(len(beat_times)),
        "beats": [round(float(v), 3) for v in beat_times],
        "downbeat_phase": phase,
        "phase_scores": [round(v, 4) for v in phase_scores],
        "bars": [round(float(v), 3) for v in bars],
        "bar_db": bar_db,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Analyze WAV beats, bars, downbeat phase, and per-bar dB.")
    ap.add_argument("input_audio", type=Path, help="Path to WAV (or FFmpeg-readable) audio file")
    ap.add_argument("output_json", type=Path, help="Output JSON path (e.g. step0/beats.json)")
    ap.add_argument("--bpm-prior", type=float, default=120.0, help="Log-Gaussian tempo prior (default: 120)")
    ap.add_argument("--min-bpm", type=float, default=60.0)
    ap.add_argument("--max-bpm", type=float, default=200.0)
    ap.add_argument("--beats-per-bar", type=int, default=4)
    args = ap.parse_args(argv)

    res = analyze_beats(
        args.input_audio,
        bpm_prior=args.bpm_prior,
        min_bpm=args.min_bpm,
        max_bpm=args.max_bpm,
        beats_per_bar=args.beats_per_bar,
    )
    args.output_json.parent.mkdir(parents=True, exist_ok=True)
    args.output_json.write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")

    beats = np.array(res["beats"], dtype=np.float64)
    ibi = np.diff(beats) if len(beats) > 1 else np.array([0.0])
    print(
        f"[beats] bpm={res['bpm']:.2f}  beats={res['beat_count']}  "
        f"bars={len(res['bars'])}  phase={res['downbeat_phase']}"
    )
    print(
        f"[beats] ibi median={np.median(ibi):.3f}s std={ibi.std():.3f}s "
        f"-> {args.output_json}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
