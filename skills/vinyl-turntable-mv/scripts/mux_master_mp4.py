#!/usr/bin/env python3
"""Deterministic FFmpeg BT.709 H.264 + AAC 320k audio-aligned master muxer & verifier.

Uses ``-fps_mode passthrough`` (FFmpeg 7/8/9+ compliant replacement for deprecated ``-vsync 0``),
explicit BT.709 color tagging, exact frame-to-second audio offset alignment
(``start_sec = (frame_start - 1) / fps``), and automatic ``ffprobe`` verification.

Usage:
    python mux_master_mp4.py --frames ./frames --start 1111 --end 3150 --fps 30 \
        --audio song.wav --out master.mp4 --crf 12
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
from pathlib import Path


def verify_frame_sequence(frames_dir: Path, prefix: str, start: int, end: int, min_bytes: int) -> list[int]:
    missing = []
    for fr in range(start, end + 1):
        p = frames_dir / f"{prefix}{fr:04d}.png"
        if not p.exists() or p.stat().st_size < min_bytes:
            missing.append(fr)
    return missing


def probe_media(ffprobe_bin: str, media_path: Path) -> dict:
    cmd = [
        ffprobe_bin, "-v", "error",
        "-print_format", "json",
        "-show_format", "-show_streams",
        str(media_path),
    ]
    out = subprocess.run(cmd, capture_output=True, text=True, check=True).stdout
    return json.loads(out)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Mux rendered PNG sequence + WAV audio into BT.709 MP4 master.")
    ap.add_argument("--frames", type=Path, required=True, help="Directory containing PNG frame sequence")
    ap.add_argument("--prefix", type=str, default="frame_", help="Filename prefix before %04d.png")
    ap.add_argument("--start", type=int, required=True, help="First frame number")
    ap.add_argument("--end", type=int, required=True, help="Last frame number (inclusive)")
    ap.add_argument("--fps", type=float, default=30.0)
    ap.add_argument("--audio", type=Path, default=None, help="Optional lossless WAV/FLAC audio track")
    ap.add_argument("--audio-offset", type=float, default=None, help="Override audio start seconds (default: (start-1)/fps)")
    ap.add_argument("--out", type=Path, required=True, help="Output MP4 path")
    ap.add_argument("--crf", type=int, default=12, help="H.264 CRF (12=master, 16=share)")
    ap.add_argument("--preset", type=str, default="slow")
    ap.add_argument("--min-bytes", type=int, default=10240)
    args = ap.parse_args(argv)

    ffmpeg = shutil.which("ffmpeg")
    ffprobe = shutil.which("ffprobe")
    if not ffmpeg or not ffprobe:
        raise RuntimeError("ffmpeg and ffprobe must be installed and available on PATH.")

    missing = verify_frame_sequence(args.frames, args.prefix, args.start, args.end, args.min_bytes)
    if missing:
        preview = missing[:12]
        raise RuntimeError(
            f"Found {len(missing)} missing/corrupt frames (first few: {preview}). "
            "Re-render missing frames before muxing."
        )

    total_frames = args.end - args.start + 1
    expected_dur = total_frames / args.fps
    start_sec = args.audio_offset if args.audio_offset is not None else (args.start - 1) / args.fps

    pattern = str(args.frames / f"{args.prefix}%04d.png")
    args.out.parent.mkdir(parents=True, exist_ok=True)

    cmd = [
        ffmpeg, "-y",
        "-framerate", str(args.fps),
        "-start_number", str(args.start),
        "-i", pattern,
    ]
    if args.audio is not None:
        cmd += ["-ss", f"{start_sec:.6f}", "-t", f"{expected_dur:.6f}", "-i", str(args.audio)]

    cmd += [
        "-frames:v", str(total_frames),
        "-fps_mode", "passthrough",
        "-c:v", "libx264",
        "-preset", args.preset,
        "-crf", str(args.crf),
        "-pix_fmt", "yuv420p",
        "-colorspace", "bt709",
        "-color_primaries", "bt709",
        "-color_trc", "bt709",
        "-color_range", "tv",
    ]
    if args.audio is not None:
        cmd += ["-c:a", "aac", "-b:a", "320k", "-ar", "48000", "-shortest"]
    cmd += ["-movflags", "+faststart", str(args.out)]

    print("[mux] Running:", " ".join(cmd))
    subprocess.run(cmd, check=True)

    info = probe_media(ffprobe, args.out)
    v_stream = next((s for s in info["streams"] if s["codec_type"] == "video"), {})
    a_stream = next((s for s in info["streams"] if s["codec_type"] == "audio"), None)
    actual_dur = float(info["format"]["duration"])
    nb_frames = int(v_stream.get("nb_frames", 0))
    drift_ms = abs(actual_dur - expected_dur) * 1000.0

    print(
        f"[mux] VERIFIED {args.out.name} | "
        f"{v_stream.get('width')}x{v_stream.get('height')} | "
        f"frames={nb_frames}/{total_frames} | dur={actual_dur:.4f}s (drift={drift_ms:.2f}ms) | "
        f"audio={'AAC ' + str(a_stream.get('sample_rate')) + 'Hz' if a_stream else 'none'}"
    )
    if nb_frames != total_frames:
        raise RuntimeError(f"Frame count mismatch: expected {total_frames}, got {nb_frames}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
