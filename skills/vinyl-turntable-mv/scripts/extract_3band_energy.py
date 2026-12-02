#!/usr/bin/env python3
"""Extract 30 fps 3-band audio energy (low/mid/high + vocal + onset flux) and beat frames.

Outputs ``energy_30fps.json`` and ``beats.json`` consumable directly by
``cinema_kit/cinema_audio_driver.py`` for beat-reactive Blender scene lighting.

Uses NumPy/SciPy FFT band-splitting when available, and gracefully falls back to a
pure Python stdlib two-pole IIR band splitter so it runs anywhere (including Blender's
embedded Python without pip packages).

Usage:
    python extract_3band_energy.py song.wav --out-dir ./step0 --fps 30 [--duration 100.0]
"""

from __future__ import annotations

import argparse
import json
import math
import struct
import wave
from pathlib import Path
from typing import Dict, List, Optional, Tuple


def _read_wav_mono(wav_path: Path, max_duration: Optional[float] = None) -> Tuple[List[float], int]:
    """Read 16/24/32-bit PCM WAV into normalized mono float samples in [-1, 1]."""
    with wave.open(str(wav_path), "rb") as wf:
        ch = wf.getnchannels()
        sw = wf.getsampwidth()
        sr = wf.getframerate()
        n_total = wf.getnframes()
        if max_duration is not None and max_duration > 0:
            n_total = min(n_total, int(round(max_duration * sr)))
        raw = wf.readframes(n_total)

    if sw == 2:
        vals = struct.unpack(f"<{n_total * ch}h", raw)
        scale = 32768.0
    elif sw == 4:
        vals = struct.unpack(f"<{n_total * ch}i", raw)
        scale = 2147483648.0
    elif sw == 3:
        vals = []
        for i in range(0, len(raw), 3):
            b0, b1, b2 = raw[i], raw[i + 1], raw[i + 2]
            v = b0 | (b1 << 8) | (b2 << 16)
            if v & 0x800000:
                v -= 0x1000000
            vals.append(v)
        scale = 8388608.0
    else:
        raise ValueError(f"Unsupported WAV sample width: {sw} bytes")

    if ch == 1:
        mono = [v / scale for v in vals]
    else:
        mono = [sum(vals[i : i + ch]) / (ch * scale) for i in range(0, len(vals), ch)]
    return mono, sr


def _normalize_percentile(arr: List[float], lo_pct: float = 5.0, hi_pct: float = 95.0) -> List[float]:
    if not arr:
        return []
    s = sorted(arr)
    n = len(s)
    lo = s[min(n - 1, max(0, int(lo_pct / 100.0 * (n - 1))))]
    hi = s[min(n - 1, max(0, int(hi_pct / 100.0 * (n - 1))))]
    span = max(1e-9, hi - lo)
    return [max(0.0, min(1.0, (v - lo) / span)) for v in arr]


def _estimate_bpm_and_beats(flux: List[float], fps: float, bpm_min: float = 60.0, bpm_max: float = 160.0) -> Tuple[float, List[int]]:
    """Estimate tempo via lag autocorrelation of onset flux and snap beat frames."""
    n = len(flux)
    if n < int(fps * 2):
        return 100.0, list(range(1, n + 1, max(1, int(round(fps * 0.6)))))
    mean_f = sum(flux) / n
    centered = [v - mean_f for v in flux]

    lag_min = max(4, int(round(fps * 60.0 / bpm_max)))
    lag_max = min(n // 2, int(round(fps * 60.0 / bpm_min)))
    best_lag = lag_min
    best_score = -1e18
    for lag in range(lag_min, lag_max + 1):
        acc = 0.0
        cnt = n - lag
        for i in range(cnt):
            acc += centered[i] * centered[i + lag]
        score = acc / max(1, cnt)
        if score > best_score:
            best_score = score
            best_lag = lag

    bpm = round(60.0 * fps / max(1.0, float(best_lag)), 2)
    # Find strongest initial phase offset within [0, best_lag)
    best_phase = 0
    best_phase_sum = -1.0
    for ph in range(best_lag):
        s_val = sum(flux[k] for k in range(ph, n, best_lag))
        if s_val > best_phase_sum:
            best_phase_sum = s_val
            best_phase = ph

    beats_frame = [k + 1 for k in range(best_phase, n, best_lag)]
    return bpm, beats_frame


def analyze_3band_wav(
    wav_path: Path,
    *,
    fps: int = 30,
    max_duration: Optional[float] = None,
) -> Tuple[Dict, Dict]:
    """Compute per-frame normalized 3-band energy curves and beat markers from a PCM WAV."""
    mono, sr = _read_wav_mono(wav_path, max_duration=max_duration)
    dur_sec = len(mono) / float(sr)
    n_frames = max(1, int(round(dur_sec * fps)))
    hop = sr / float(fps)

    try:
        import numpy as np

        sig = np.asarray(mono, dtype=np.float32)
        win_len = max(256, 1 << int(math.ceil(math.log2(max(256, int(hop * 2.0))))))
        window = np.hanning(win_len).astype(np.float32)
        freqs = np.fft.rfftfreq(win_len, d=1.0 / sr)
        m_bass = (freqs >= 20.0) & (freqs < 200.0)
        m_mid = (freqs >= 200.0) & (freqs < 2000.0)
        m_vocal = (freqs >= 300.0) & (freqs < 3200.0)
        m_high = (freqs >= 2000.0) & (freqs <= min(12000.0, sr * 0.48))

        rms_raw, bass_raw, mid_raw, vocal_raw, high_raw, flux_raw = [], [], [], [], [], []
        prev_mag = None
        for fi in range(n_frames):
            c = int(round((fi + 0.5) * hop))
            i0 = max(0, c - win_len // 2)
            seg = sig[i0 : i0 + win_len]
            if len(seg) < win_len:
                seg = np.pad(seg, (0, win_len - len(seg)))
            rms_raw.append(float(np.sqrt(np.mean(seg * seg) + 1e-12)))
            mag = np.abs(np.fft.rfft(seg * window))
            bass_raw.append(float(np.sqrt(np.mean(mag[m_bass] ** 2) + 1e-12)) if np.any(m_bass) else 0.0)
            mid_raw.append(float(np.sqrt(np.mean(mag[m_mid] ** 2) + 1e-12)) if np.any(m_mid) else 0.0)
            vocal_raw.append(float(np.sqrt(np.mean(mag[m_vocal] ** 2) + 1e-12)) if np.any(m_vocal) else 0.0)
            high_raw.append(float(np.sqrt(np.mean(mag[m_high] ** 2) + 1e-12)) if np.any(m_high) else 0.0)
            if prev_mag is None:
                flux_raw.append(0.0)
            else:
                diff = mag - prev_mag
                flux_raw.append(float(np.mean(np.maximum(0.0, diff))))
            prev_mag = mag
    except ImportError:
        # Pure stdlib fallback: cascaded 1-pole RC low-pass filters splitting <200Hz / 200-2000Hz / >2000Hz
        a_lo = 1.0 - math.exp(-2.0 * math.pi * 200.0 / sr)
        a_hi = 1.0 - math.exp(-2.0 * math.pi * 2000.0 / sr)
        lp_lo = 0.0
        lp_hi = 0.0
        bass_sig, mid_sig, high_sig = [], [], []
        for x in mono:
            lp_lo += a_lo * (x - lp_lo)
            lp_hi += a_hi * (x - lp_hi)
            bass_sig.append(lp_lo)
            mid_sig.append(lp_hi - lp_lo)
            high_sig.append(x - lp_hi)

        rms_raw, bass_raw, mid_raw, vocal_raw, high_raw, flux_raw = [], [], [], [], [], []
        prev_r = 0.0
        for fi in range(n_frames):
            i0 = int(fi * hop)
            i1 = min(len(mono), max(i0 + 1, int((fi + 1) * hop)))
            n_s = max(1, i1 - i0)
            r = math.sqrt(sum(v * v for v in mono[i0:i1]) / n_s)
            b = math.sqrt(sum(v * v for v in bass_sig[i0:i1]) / n_s)
            m = math.sqrt(sum(v * v for v in mid_sig[i0:i1]) / n_s)
            h = math.sqrt(sum(v * v for v in high_sig[i0:i1]) / n_s)
            rms_raw.append(r)
            bass_raw.append(b)
            mid_raw.append(m)
            vocal_raw.append(0.75 * m + 0.25 * h)
            high_raw.append(h)
            flux_raw.append(max(0.0, r - prev_r))
            prev_r = r

    rms_n = _normalize_percentile(rms_raw)
    bass_n = _normalize_percentile(bass_raw)
    mid_n = _normalize_percentile(mid_raw)
    vocal_n = _normalize_percentile(vocal_raw)
    high_n = _normalize_percentile(high_raw)
    flux_n = _normalize_percentile(flux_raw, lo_pct=10.0, hi_pct=97.0)

    bpm, beats_frame = _estimate_bpm_and_beats(flux_n, float(fps))
    beats_sec = [round((bf - 1) / float(fps), 4) for bf in beats_frame]

    energy_payload = {
        "source": wav_path.name,
        "fps": int(fps),
        "sample_rate": int(sr),
        "duration_sec": round(dur_sec, 4),
        "n_frames": int(n_frames),
        "bpm": bpm,
        "rms": [round(v, 5) for v in rms_n],
        "bass": [round(v, 5) for v in bass_n],
        "mid": [round(v, 5) for v in mid_n],
        "vocal": [round(v, 5) for v in vocal_n],
        "high": [round(v, 5) for v in high_n],
        "onset_flux": [round(v, 5) for v in flux_n],
    }
    beats_payload = {
        "source": wav_path.name,
        "fps": int(fps),
        "duration_sec": round(dur_sec, 4),
        "estimated_bpm": bpm,
        "beat_interval_sec": round(60.0 / max(20.0, bpm), 5),
        "beat_count": len(beats_frame),
        "beats_frame": beats_frame,
        "beats_sec": beats_sec,
    }
    return energy_payload, beats_payload


def main() -> int:
    ap = argparse.ArgumentParser(description="Extract 30 fps 3-band energy & beat frames from a PCM WAV.")
    ap.add_argument("wav", type=Path, help="Input PCM WAV path")
    ap.add_argument("--out-dir", type=Path, required=True, help="Output directory for energy_30fps.json & beats.json")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--duration", type=float, default=None, help="Optional max duration in seconds")
    args = ap.parse_args()

    energy, beats = analyze_3band_wav(args.wav, fps=args.fps, max_duration=args.duration)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    e_path = args.out_dir / "energy_30fps.json"
    b_path = args.out_dir / "beats.json"
    e_path.write_text(json.dumps(energy, indent=2), encoding="utf-8")
    b_path.write_text(json.dumps(beats, indent=2), encoding="utf-8")
    print(f"[extract_3band_energy] BPM={beats['estimated_bpm']} ({beats['beat_count']} beats) -> {e_path}, {b_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
