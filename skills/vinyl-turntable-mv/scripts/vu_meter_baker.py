#!/usr/bin/env python3
"""Zero-dependency WAV VU meter ballistic analyzer & Blender 5.x Layered Action baker.

Uses ONLY Python's standard library (``wave``, ``struct``, ``math``) so it runs
inside Blender's embedded Python with zero external packages AND works as a
standalone CLI diagnostic tool.

Algorithm (battle-tested in production turntable MV renders):
1. Seek-only PCM WAV reader (supports 8/16/24/32-bit mono/stereo/multi-channel).
2. Two-pole 180 Hz low-pass filter to separate kick/drum punch from full-band RMS.
3. Soft-knee analog VU compression (+0 dB knee) + short-window bass/full transient flux.
4. Auto-calibration via p08 noise floor and p82 nominal 0 dB headroom (reserving top 18%
   for peak red bars to ignite cleanly on chorus/drum hits).
5. Hardware VU ballistics: fast attack (alpha_up=0.72), exponential release (alpha_down=0.28),
   fractional top-bar illumination, and 4-frame decaying peak-hold indicator.
6. Fast batch F-curve baking via ``foreach_set('co', ...)`` with Blender 5.x Layered Actions
   and Blender 4.x legacy ``action.fcurves`` compatibility.

CLI usage:
    python vu_meter_baker.py song.wav --frame-start 1 --frame-end 900 --fps 30 --bars 16 --out-json vu.json
"""

from __future__ import annotations

import argparse
import json
import math
import os
import struct
import wave
from pathlib import Path

try:
    import bpy  # type: ignore
except ImportError:
    bpy = None


def read_wav_mono_segment(wav_path: str | Path, t_start: float, t_end: float) -> tuple[list[float], dict]:
    """Read ``[t_start, t_end]`` seconds from a PCM WAV into normalized mono float [-1, 1]."""
    with wave.open(str(wav_path), "rb") as wf:
        nch = wf.getnchannels()
        sw = wf.getsampwidth()
        sr = wf.getframerate()
        nfr = wf.getnframes()

        i0 = max(0, int(math.floor(t_start * sr)))
        i1 = min(nfr, int(math.ceil(t_end * sr)))
        count = max(0, i1 - i0)
        wf.setpos(i0)
        raw = wf.readframes(count)

    info = {
        "channels": nch,
        "sampwidth": sw,
        "sample_rate": sr,
        "total_frames": nfr,
        "start_sample": i0,
    }
    if count == 0:
        return [], info

    if sw == 2:
        vals = struct.unpack(f"<{count * nch}h", raw)
        inv = 1.0 / (32768.0 * nch)
        if nch == 1:
            mono = [v * inv for v in vals]
        elif nch == 2:
            mono = [(vals[k] + vals[k + 1]) * inv for k in range(0, len(vals), 2)]
        else:
            mono = [sum(vals[k : k + nch]) * inv for k in range(0, len(vals), nch)]
    elif sw == 1:
        inv = 1.0 / (128.0 * nch)
        if nch == 1:
            mono = [(b - 128) * inv for b in raw]
        else:
            mono = [
                sum(raw[k + c] - 128 for c in range(nch)) * inv
                for k in range(0, len(raw), nch)
            ]
    elif sw == 3:
        inv = 1.0 / (8388608.0 * nch)
        mono = []
        stride = 3 * nch
        for base in range(0, len(raw), stride):
            acc = 0.0
            for c in range(nch):
                off = base + c * 3
                v = raw[off] | (raw[off + 1] << 8) | (raw[off + 2] << 16)
                if v & 0x800000:
                    v -= 0x1000000
                acc += v
            mono.append(acc * inv)
    elif sw == 4:
        vals = struct.unpack(f"<{count * nch}i", raw)
        inv = 1.0 / (2147483648.0 * nch)
        if nch == 1:
            mono = [v * inv for v in vals]
        else:
            mono = [sum(vals[k : k + nch]) * inv for k in range(0, len(vals), nch)]
    else:
        raise ValueError(f"Unsupported WAV sample width: {sw} bytes")

    return mono, info


def lowpass_2pole(mono: list[float], sr: int, fc: float = 180.0) -> list[float]:
    """Two-pole IIR low-pass filter to isolate kick/bass transients."""
    dt = 1.0 / max(1.0, float(sr))
    rc = 1.0 / (2.0 * math.pi * fc)
    a = dt / (rc + dt)
    lp1 = 0.0
    lp2 = 0.0
    out = [0.0] * len(mono)
    for i, x in enumerate(mono):
        lp1 += a * (x - lp1)
        lp2 += a * (lp1 - lp2)
        out[i] = lp2
    return out


def analyze_wav_vu(
    wav_path: str | Path,
    frame_start: int = 1,
    frame_end: int = 900,
    fps: float = 30.0,
    n_bars: int = 16,
    audio_offset_sec: float = 0.0,
    window_frames: float = 1.5,
    alpha_up: float = 0.72,
    alpha_down: float = 0.28,
    peak_hold_frames: int = 4,
    unlit_floor: float = 0.02,
    bass_knee_db: float = -21.8,
) -> dict:
    """Compute per-frame VU levels and ``n_bars x n_frames`` illumination matrix [0..1].

    Frame-to-time contract: ``t = (frame - 1) / fps + audio_offset_sec``.
    """
    pad_frames = 12
    t_pad_lo = max(0.0, (frame_start - pad_frames - 2) / fps + audio_offset_sec)
    t_pad_hi = max(t_pad_lo + 0.1, (frame_end + 4) / fps + audio_offset_sec)
    mono, info = read_wav_mono_segment(wav_path, t_pad_lo, t_pad_hi)
    if not mono:
        raise RuntimeError(f"WAV segment empty for frames {frame_start}..{frame_end}: {wav_path}")

    sr = info["sample_rate"]
    i0 = info["start_sample"]
    bass = lowpass_2pole(mono, sr, fc=180.0)

    half_win = max(8, int(round(0.5 * (window_frames / fps) * sr)))
    n_mono = len(mono)

    full_db: dict[int, float] = {}
    bass_db: dict[int, float] = {}
    for f in range(frame_start - pad_frames, frame_end + 1):
        t = (f - 1) / fps + audio_offset_sec
        c = int(round(t * sr)) - i0
        a = max(0, c - half_win)
        b = min(n_mono, c + half_win)
        cnt = max(1, b - a)
        sf = 0.0
        sb = 0.0
        for idx in range(a, b):
            xf = mono[idx]
            xb = bass[idx]
            sf += xf * xf
            sb += xb * xb
        full_db[f] = 20.0 * math.log10(math.sqrt(sf / cnt) + 1e-7)
        bass_db[f] = 20.0 * math.log10(math.sqrt(sb / cnt) + 1e-7)

    metric: dict[int, float] = {}
    for f in range(frame_start, frame_end + 1):
        b_val = bass_db[f]
        b_eff = b_val if b_val <= bass_knee_db else bass_knee_db + (b_val - bass_knee_db) * 0.22
        prev_b = sum(bass_db[k] for k in range(f - 6, f - 1)) / 5.0
        prev_f = sum(full_db[k] for k in range(f - 6, f - 1)) / 5.0
        flux_b = min(max(0.0, b_val - prev_b), 8.0)
        flux_f = min(max(0.0, full_db[f] - prev_f), 6.0)
        metric[f] = 0.18 * full_db[f] + 0.82 * b_eff + 0.30 * flux_b + 0.14 * flux_f

    sorted_m = sorted(metric.values())
    n_m = len(sorted_m)

    def pct(q: float) -> float:
        return sorted_m[min(n_m - 1, max(0, int(round(q * (n_m - 1)))))]

    db_lo = pct(0.08)
    db_hi = pct(0.82)
    db_span = max(1e-6, db_hi - db_lo)

    frames = list(range(frame_start, frame_end + 1))
    levels: list[float] = []
    bar_counts: list[float] = []
    bar_matrix = [[unlit_floor] * len(frames) for _ in range(n_bars)]

    cur = 0.08
    peak_bar = -1
    peak_age = 0

    for fi, f in enumerate(frames):
        x = max(0.0, min(1.0, (metric[f] - db_lo) / db_span))
        tgt = 0.06 + 0.94 * (x ** 1.48)
        alpha = alpha_up if tgt > cur else alpha_down
        cur = cur + alpha * (tgt - cur)

        levels.append(cur)
        active = cur * n_bars
        bar_counts.append(active)

        cur_top = -1
        for bi in range(n_bars):
            fill = max(0.0, min(1.0, active - bi))
            val = max(unlit_floor, fill)
            bar_matrix[bi][fi] = val
            if fill >= 0.20:
                cur_top = bi

        if cur_top >= peak_bar:
            peak_bar = cur_top
            peak_age = 0
        else:
            peak_age += 1
            if peak_age > peak_hold_frames:
                peak_bar = cur_top
                peak_age = 0
            elif 0 <= peak_bar < n_bars and peak_bar > cur_top:
                hold_val = 0.84 * (1.0 - 0.19 * peak_age)
                if hold_val > bar_matrix[peak_bar][fi]:
                    bar_matrix[peak_bar][fi] = hold_val

    return {
        "frames": frames,
        "levels": levels,
        "bar_counts": bar_counts,
        "bar_matrix": bar_matrix,
        "wav_info": info,
        "stats": {
            "db_lo_p08": round(db_lo, 2),
            "db_p50": round(pct(0.50), 2),
            "db_hi_p82": round(db_hi, 2),
            "db_p98": round(pct(0.98), 2),
        },
    }


def _iter_action_fcurves(action) -> list:
    if action is None:
        return []
    if hasattr(action, "layers"):
        out = []
        for ly in action.layers:
            for st in ly.strips:
                for cb in getattr(st, "channelbags", []):
                    out.extend(list(cb.fcurves))
        return out
    return list(getattr(action, "fcurves", []))


def _clear_color_fcurves(obj) -> None:
    ad = obj.animation_data
    if not ad or not ad.action:
        return
    act = ad.action
    if hasattr(act, "layers"):
        for ly in act.layers:
            for st in ly.strips:
                for cb in getattr(st, "channelbags", []):
                    for fc in [c for c in cb.fcurves if c.data_path == "color"]:
                        cb.fcurves.remove(fc)
    elif hasattr(act, "fcurves"):
        for fc in [c for c in act.fcurves if c.data_path == "color"]:
            act.fcurves.remove(fc)


def _find_fcurve(obj, data_path: str = "color", array_index: int = 0):
    ad = obj.animation_data
    if not ad or not ad.action:
        return None
    for fc in _iter_action_fcurves(ad.action):
        if fc.data_path == data_path and fc.array_index == array_index:
            return fc
    return None


def bake_vu_meter(
    led_bars: list,
    wav_path: str | Path | None = None,
    frame_start: int = 1,
    frame_end: int = 900,
    fps: float = 30.0,
    audio_offset_sec: float = 0.0,
    lead_in_zero_until: int | None = None,
    fade_in_frames: int = 8,
    fade_out_start: int | None = None,
    fade_out_frames: int = 6,
) -> dict | None:
    """Bake WAV VU ballistics into ``obj.color[0]`` (R channel) of each LED bar object.

    Supports optional ``lead_in_zero_until`` and ``fade_out_start`` envelopes so the
    VU meter stays completely dark before the stylus drops and returns to 0.0 before
    the final seamless loop frame.
    """
    bars = list(led_bars or [])
    n_bars = len(bars)
    if n_bars == 0:
        return None

    if not wav_path or not os.path.isfile(str(wav_path)):
        for bi, obj in enumerate(bars):
            frac = max(0.04, 1.0 - (bi / max(1, n_bars)) * 0.72)
            obj.color = (frac, 1.0, 1.0, 1.0)
        return {"fallback": True, "n_bars": n_bars}

    data = analyze_wav_vu(
        wav_path=wav_path,
        frame_start=frame_start,
        frame_end=frame_end,
        fps=fps,
        n_bars=n_bars,
        audio_offset_sec=audio_offset_sec,
    )
    frames = data["frames"]
    bar_matrix = data["bar_matrix"]

    # Optional clean-loop fade envelopes (dark before needle drop & after tail fade)
    if lead_in_zero_until is not None or fade_out_start is not None:
        for fi, f in enumerate(frames):
            gain = 1.0
            if lead_in_zero_until is not None:
                if f <= lead_in_zero_until:
                    gain = 0.0
                elif f < lead_in_zero_until + max(1, fade_in_frames):
                    gain = min(gain, (f - lead_in_zero_until) / float(max(1, fade_in_frames)))
            if fade_out_start is not None:
                if f >= fade_out_start + max(1, fade_out_frames):
                    gain = 0.0
                elif f > fade_out_start:
                    gain = min(gain, 1.0 - (f - fade_out_start) / float(max(1, fade_out_frames)))
            if gain < 1.0:
                for bi in range(n_bars):
                    bar_matrix[bi][fi] *= gain

    if bpy is None:
        return data

    n_frames = len(frames)
    cur_f = bpy.context.scene.frame_current if bpy.context and bpy.context.scene else frame_start
    cur_idx = min(n_frames - 1, max(0, cur_f - frame_start))

    for bi, obj in enumerate(bars):
        vals = bar_matrix[bi]
        _clear_color_fcurves(obj)
        obj.color = (float(vals[0]), 1.0, 1.0, 1.0)
        obj.keyframe_insert("color", index=0, frame=frames[0])

        fc = _find_fcurve(obj, "color", 0)
        if fc is not None and n_frames > 1:
            fc.keyframe_points.add(n_frames - 1)
            co_flat = []
            for f, v in zip(frames, vals):
                co_flat.append(float(f))
                co_flat.append(float(v))
            fc.keyframe_points.foreach_set("co", co_flat)
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"
            fc.update()
        else:
            for f, v in zip(frames[1:], vals[1:]):
                obj.color = (float(v), 1.0, 1.0, 1.0)
                obj.keyframe_insert("color", index=0, frame=f)
            fc = _find_fcurve(obj, "color", 0)
            if fc is not None:
                for kp in fc.keyframe_points:
                    kp.interpolation = "LINEAR"

        obj.color = (float(vals[cur_idx]), 1.0, 1.0, 1.0)

    print(
        f"[vu_meter_baker] Baked {n_bars} LED bars across f{frame_start}..{frame_end} "
        f"from {os.path.basename(str(wav_path))}"
    )
    return data


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Analyze a PCM WAV into hardware VU meter bar levels.")
    ap.add_argument("wav_path", type=Path, help="Input PCM WAV file")
    ap.add_argument("--frame-start", type=int, default=1)
    ap.add_argument("--frame-end", type=int, default=300)
    ap.add_argument("--fps", type=float, default=30.0)
    ap.add_argument("--bars", type=int, default=16)
    ap.add_argument("--offset-sec", type=float, default=0.0)
    ap.add_argument("--out-json", type=Path, default=None, help="Optional output JSON summary")
    args = ap.parse_args(argv)

    res = analyze_wav_vu(
        wav_path=args.wav_path,
        frame_start=args.frame_start,
        frame_end=args.frame_end,
        fps=args.fps,
        n_bars=args.bars,
        audio_offset_sec=args.offset_sec,
    )
    info = res["wav_info"]
    st = res["stats"]
    print(
        f"[vu] sr={info['sample_rate']}Hz ch={info['channels']} sw={info['sampwidth']}B "
        f"frames={args.frame_start}..{args.frame_end} | "
        f"p08={st['db_lo_p08']}dB p50={st['db_p50']}dB p82={st['db_hi_p82']}dB p98={st['db_p98']}dB"
    )
    # Print 6 evenly spaced ASCII VU meter snapshots
    n_f = len(res["frames"])
    for idx in sorted({0, n_f // 5, 2 * n_f // 5, 3 * n_f // 5, 4 * n_f // 5, n_f - 1}):
        f = res["frames"][idx]
        bvals = [res["bar_matrix"][b][idx] for b in range(args.bars)]
        peak_cut = max(0, args.bars - 2)
        vis = "".join(
            ("R" if b >= peak_cut else "#")
            if bvals[b] >= 0.75
            else (("r" if b >= peak_cut else "+") if bvals[b] >= 0.18 else ".")
            for b in range(args.bars)
        )
        print(f"  f{f:04d} ({(f - 1) / args.fps:6.2f}s): {res['bar_counts'][idx]:5.2f}/{args.bars} [{vis}]")

    if args.out_json is not None:
        args.out_json.parent.mkdir(parents=True, exist_ok=True)
        args.out_json.write_text(json.dumps(res, indent=2), encoding="utf-8")
        print(f"[vu] written -> {args.out_json}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
