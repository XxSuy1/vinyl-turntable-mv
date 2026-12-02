#!/usr/bin/env python3
"""Per-character / per-token vocal onset aligner using mid-side subtraction + DP.

Extracts vocal-band spectral flux (180–4200 Hz) after stereo mid-side vocal isolation,
then uses dynamic programming to align each character/token inside every lyric line
in ``lyrics.json`` (or an ``.srt`` subtitle file). Optionally emits an audible
click-track WAV to verify timing by ear before animating in Blender.

Dependencies: numpy, scipy, ffmpeg (optional fallback for ID3-tagged/non-WAV audio).

Usage:
    python align_char_onsets.py song.wav lyrics.json char_onsets.json \
        --start 38.0 --end 106.0 --click-out char_onsets_check.wav
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.ndimage import uniform_filter1d
from scipy.signal import find_peaks, stft


def parse_srt_to_lyrics(srt_path: Path) -> list[dict]:
    """Convert standard UTF-8 SRT into [{i, start, end, text}, ...] format."""
    raw = srt_path.read_text(encoding="utf-8-sig")
    blocks = re.split(r"\r?\n\r?\n+", raw.strip())
    ts_re = re.compile(
        r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)"
    )

    def to_sec(h: str, m: str, s: str, ms: str) -> float:
        return int(h) * 3600 + int(m) * 60 + int(s) + int(ms.ljust(3, "0")[:3]) / 1000.0

    items = []
    for block in blocks:
        lines = [ln.strip() for ln in block.splitlines() if ln.strip()]
        if len(lines) < 2:
            continue
        m = ts_re.search(lines[1]) or ts_re.search(lines[0])
        if not m:
            continue
        text_start = 2 if ts_re.search(lines[1]) else 1
        text = " ".join(lines[text_start:]).strip()
        if not text:
            continue
        items.append(
            {
                "i": len(items),
                "start": round(to_sec(*m.groups()[:4]), 3),
                "end": round(to_sec(*m.groups()[4:]), 3),
                "text": text,
            }
        )
    return items


def load_stereo_audio(audio_path: Path, sr: int = 44100) -> tuple[int, np.ndarray]:
    """Decode audio into float32 stereo [-1, 1] using FFmpeg when available, else SciPy."""
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg:
        cmd = [
            ffmpeg, "-v", "error", "-i", str(audio_path),
            "-f", "s16le", "-ac", "2", "-ar", str(sr), "-",
        ]
        raw = subprocess.run(cmd, capture_output=True, check=True).stdout
        x = np.frombuffer(raw, dtype=np.int16).reshape(-1, 2).astype(np.float32) / 32768.0
        return sr, x

    wav_sr, data = wavfile.read(str(audio_path))
    x = data.astype(np.float32) / 32768.0
    if x.ndim == 1:
        x = np.stack([x, x], axis=1)
    elif x.shape[1] > 2:
        x = x[:, :2]
    return int(wav_sr), x


def tokenize_line(text: str, mode: str = "auto") -> list[str]:
    """Tokenize into CJK characters (char mode) or whitespace words (word mode)."""
    if mode == "char":
        return [c for c in text if c.strip()]
    if mode == "word":
        return [w for w in text.split() if w]
    # Auto: if >35% CJK ideographs, split per character; else split per word
    non_ws = [c for c in text if not c.isspace()]
    cjk = sum(1 for c in non_ws if "\u4e00" <= c <= "\u9fff")
    if non_ws and (cjk / len(non_ws)) > 0.35:
        return non_ws
    return [w for w in text.split() if w]


def pick_onsets_dp(
    times: np.ndarray,
    flux: np.ndarray,
    fps_t: float,
    start: float,
    end: float,
    count: int,
    min_gap: float = 0.10,
    alpha: float = 1.6,
) -> list[float]:
    if count <= 0:
        return []
    mask = (times >= start - 0.18) & (times <= end - 0.05)
    tt, fl = times[mask], flux[mask]
    if len(tt) < 3:
        return list(np.linspace(start, end, count, endpoint=False))
    peaks, _ = find_peaks(fl, distance=max(1, int(0.09 * fps_t)))
    ct, cw = tt[peaks], fl[peaks]
    if len(ct) < count:
        return list(np.linspace(start, end, count, endpoint=False))

    cw = cw / (float(cw.max()) + 1e-9)
    dur = max(0.3, end - start)
    # Slight front-bias (0.92) accounts for sustained final syllables
    expected = start + dur * np.arange(count) / count * 0.92
    n_cand = len(ct)
    neg = -1e9
    dp = np.full((count, n_cand), neg, dtype=np.float64)
    back = np.zeros((count, n_cand), dtype=int)

    for j in range(n_cand):
        anchor_pen = 2.0 * max(0.0, abs(ct[j] - start) - 0.20)
        dp[0, j] = cw[j] - alpha * abs(ct[j] - expected[0]) / dur - anchor_pen

    for i in range(1, count):
        for j in range(n_cand):
            cands = [k for k in range(j) if ct[j] - ct[k] >= min_gap]
            if not cands:
                continue
            best_k = max(cands, key=lambda k: dp[i - 1, k])
            dp[i, j] = dp[i - 1, best_k] + cw[j] - alpha * abs(ct[j] - expected[i]) / dur
            back[i, j] = best_k

    best_last = int(np.argmax(dp[count - 1]))
    if dp[count - 1, best_last] <= neg / 2.0:
        return list(np.linspace(start, end, count, endpoint=False))

    path = [best_last]
    cur = best_last
    for i in range(count - 1, 0, -1):
        cur = int(back[i, cur])
        path.append(cur)
    return [float(ct[k]) for k in reversed(path)]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Align per-character/word vocal onsets from stereo audio + lyrics.")
    ap.add_argument("audio", type=Path, help="Input stereo audio (WAV/FLAC/MP3)")
    ap.add_argument("lyrics", type=Path, help="Input lyrics.json or .srt file")
    ap.add_argument("output_json", type=Path, help="Output char_onsets.json path")
    ap.add_argument("--start", type=float, default=0.0, help="Segment start time in seconds")
    ap.add_argument("--end", type=float, default=0.0, help="Segment end time in seconds (0 = full track)")
    ap.add_argument("--fps", type=float, default=30.0, help="Target video FPS for frame preview")
    ap.add_argument("--tokens", choices=("auto", "char", "word"), default="auto")
    ap.add_argument("--click-out", type=Path, default=None, help="Optional audible click-track WAV path")
    args = ap.parse_args(argv)

    if args.lyrics.suffix.lower() == ".srt":
        lyrics = parse_srt_to_lyrics(args.lyrics)
    else:
        lyrics = json.loads(args.lyrics.read_text(encoding="utf-8"))

    sr, x = load_stereo_audio(args.audio)
    total_dur = len(x) / sr
    t0 = max(0.0, args.start)
    t1 = total_dur if args.end <= 0.0 else min(total_dur, args.end)
    if t1 <= t0:
        raise ValueError(f"Invalid analysis range [{t0}, {t1}] for duration {total_dur:.2f}s")

    seg = x[int(t0 * sr) : int(t1 * sr)]
    L, R = seg[:, 0], seg[:, 1]
    mid, side = (L + R) * 0.5, (L - R) * 0.5

    nfft, hop = 2048, 256
    freqs, t_arr, M = stft(mid, sr, nperseg=nfft, noverlap=nfft - hop)
    _, _, Sd = stft(side, sr, nperseg=nfft, noverlap=nfft - hop)
    # Spectral mid-side vocal isolation (removes wide-panned accompaniment)
    V = np.maximum(np.abs(M) - 1.1 * np.abs(Sd), 0.0)
    band = (freqs >= 180.0) & (freqs <= 4200.0)
    Vb = np.log1p(200.0 * V[band])
    flux = np.maximum(np.diff(Vb, axis=1), 0.0).sum(axis=0)
    flux = np.concatenate([[0.0], flux])
    flux = uniform_filter1d(flux, 3)

    times = t_arr + t0
    fps_t = sr / float(hop)

    results = []
    for idx, line in enumerate(lyrics):
        ls, le = float(line["start"]), float(line["end"])
        if le < t0 or ls > t1:
            continue
        toks = tokenize_line(str(line["text"]), mode=args.tokens)
        onsets = pick_onsets_dp(times, flux, fps_t, ls, le, len(toks))
        onsets_r = [round(v, 3) for v in onsets]
        frames_r = [round(v * args.fps) + 1 for v in onsets_r]
        results.append(
            {
                "i": int(line.get("i", idx)),
                "text": line["text"],
                "start": ls,
                "end": le,
                "tokens": toks,
                "onsets": onsets_r,
                "frames": frames_r,
            }
        )

    args.output_json.parent.mkdir(parents=True, exist_ok=True)
    args.output_json.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[onsets] aligned {len(results)} lines in [{t0:.2f}s, {t1:.2f}s] -> {args.output_json}")

    if args.click_out is not None:
        mix = seg.copy() * 0.8
        n_click = int(0.025 * sr)
        tt_c = np.arange(n_click) / float(sr)
        click = np.sin(2.0 * np.pi * 1800.0 * tt_c) * np.exp(-tt_c / 0.006) * 0.6
        for item in results:
            for v in item["onsets"]:
                if t0 <= v < t1 - 0.03:
                    k = int((v - t0) * sr)
                    mix[k : k + n_click] += click[:, None]
        mix = np.clip(mix, -1.0, 1.0)
        args.click_out.parent.mkdir(parents=True, exist_ok=True)
        wavfile.write(str(args.click_out), sr, (mix * 32767).astype(np.int16))
        print(f"[onsets] click-check WAV written -> {args.click_out}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
