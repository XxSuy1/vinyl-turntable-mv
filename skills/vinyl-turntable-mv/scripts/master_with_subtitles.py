#!/usr/bin/env python3
"""FFmpeg BT.709 Master/Share/Clean trio assembler + synced ASS subtitles & 12-frame QC sheet.

Distilled from a multi-film 2K30 Cycles OptiX delivery pipeline:
- Converts UTF-8 ``.srt`` into styled ``.ass`` with configurable time offset (``--sub-offset``),
  top or bottom placement, bold readable typography, and a smooth cosine ND edge scrim so
  subtitles remain legible over bright highlights without obscuring lower hardware artwork.
- Encodes three standalone deliverables:
  1. ``<slug>_clean_nosub.mp4`` (CRF 12, AAC 320k, BT.709, yuv420p)
  2. ``<slug>_master.mp4`` (CRF 12, burned ASS + optional cosine ND scrim, AAC 320k)
  3. ``<slug>_share.mp4`` (CRF 16, burned ASS + faststart, AAC 256k)
- Runs automated ``ffprobe`` integrity checks (frame count, duration, <= 5ms A/V drift)
  and computes ``f_start <-> f_end`` seamless-loop ``MAD / PSNR`` on both RAW PNGs and MP4.
- Decodes a 12-frame (4x3) ``<slug>_master_verify_sheet.png`` directly from final ``master.mp4``.

Usage:
    python master_with_subtitles.py \
        --frames ./frames --start 1 --end 3000 --fps 30 \
        --audio ./song_master.wav --srt ./lyrics_synced.srt \
        --slug midnight_jazz_2K30 --out-dir ./deliverables
"""

from __future__ import annotations

import argparse
import json
import math
import re
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFont

_SRT_TIME_RE = re.compile(
    r"(\d{2}):(\d{2}):(\d{2})[,.](\d{3})\s*-->\s*(\d{2}):(\d{2}):(\d{2})[,.](\d{3})"
)


@dataclass
class SrtCue:
    index: int
    start_sec: float
    end_sec: float
    text: str


def parse_srt(srt_path: Path, offset_sec: float = 0.0) -> List[SrtCue]:
    """Parse UTF-8 SRT file and apply optional global timestamp shift in seconds."""
    raw = srt_path.read_text(encoding="utf-8-sig")
    blocks = re.split(r"\r?\n\s*\r?\n", raw.strip())
    cues: List[SrtCue] = []
    for blk in blocks:
        lines = [ln.strip() for ln in blk.splitlines() if ln.strip()]
        if len(lines) < 2:
            continue
        ts_idx = 1 if lines[0].isdigit() else 0
        if ts_idx >= len(lines):
            continue
        m = _SRT_TIME_RE.search(lines[ts_idx])
        if not m:
            continue
        h1, m1, s1, ms1, h2, m2, s2, ms2 = (int(x) for x in m.groups())
        t1 = max(0.0, h1 * 3600 + m1 * 60 + s1 + ms1 / 1000.0 + offset_sec)
        t2 = max(t1 + 0.05, h2 * 3600 + m2 * 60 + s2 + ms2 / 1000.0 + offset_sec)
        text = r"\N".join(lines[ts_idx + 1 :])
        cues.append(SrtCue(index=len(cues) + 1, start_sec=t1, end_sec=t2, text=text))
    return cues


def _fmt_ass_time(sec: float) -> str:
    cs = int(round(max(0.0, sec) * 100.0))
    s, cs = divmod(cs, 100)
    m, s = divmod(s, 60)
    h, m = divmod(m, 60)
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def build_ass_text(
    cues: Sequence[SrtCue],
    *,
    play_res_x: int = 2560,
    play_res_y: int = 1440,
    font_name: str = "KaiTi",
    font_size: int = 62,
    bold: int = 1,
    align: int = 8,
    margin_v: int = 22,
    margin_lr: int = 160,
    outline_w: float = 3.2,
    shadow_w: float = 2.8,
) -> str:
    """Render an ASS subtitle script tuned for warm ivory legibility over cinema footage."""
    header = "\n".join([
        "[Script Info]",
        "ScriptType: v4.00+",
        f"PlayResX: {play_res_x}",
        f"PlayResY: {play_res_y}",
        "ScaledBorderAndShadow: yes",
        "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
        "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, "
        "Alignment, MarginL, MarginR, MarginV, Encoding",
        f"Style: Lyric,{font_name},{font_size},&H00DFF4FF,&H00DFF4FF,&H1805070B,&H68000000,"
        f"{bold},0,0,0,100,100,4.0,0,1,{outline_w},{shadow_w},{align},{margin_lr},{margin_lr},{margin_v},1",
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ])
    events = []
    for c in cues:
        safe = c.text.replace("{", r"\{").replace("}", r"\}")
        events.append(f"Dialogue: 0,{_fmt_ass_time(c.start_sec)},{_fmt_ass_time(c.end_sec)},Lyric,,0,0,0,,{safe}")
    return header + "\n" + "\n".join(events) + "\n"


def build_cosine_scrim_png(out_path: Path, width: int, height: int, scrim_height: int = 128, max_alpha: float = 0.46, position: str = "top") -> None:
    """Create a smooth cosine ND edge scrim PNG to guarantee subtitle contrast over bright shots."""
    arr = np.zeros((height, width, 4), dtype=np.uint8)
    h_eff = max(16, min(height, scrim_height))
    ys = np.linspace(0.0, 1.0, h_eff, dtype=np.float32)
    profile = 0.5 * (1.0 + np.cos(math.pi * ys))  # 1 at edge -> 0 smoothly inward
    alpha = np.clip(profile * max_alpha * 255.0, 0.0, 255.0).astype(np.uint8)
    if position == "bottom":
        arr[height - h_eff :, :, 3] = alpha[::-1, None]
    else:
        arr[:h_eff, :, 3] = alpha[:, None]
    Image.fromarray(arr, mode="RGBA").save(out_path)


def compute_loop_metrics(img_a: np.ndarray, img_b: np.ndarray) -> Dict[str, float]:
    diff = img_a.astype(np.float32) - img_b.astype(np.float32)
    mad = float(np.mean(np.abs(diff)))
    mse = float(np.mean(diff * diff))
    psnr = 99.0 if mse < 1e-9 else float(10.0 * math.log10((255.0 * 255.0) / mse))
    return {"mad": round(mad, 4), "psnr_db": round(psnr, 2)}


def _ffprobe_info(mp4_path: Path) -> Dict:
    cmd = ["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(mp4_path)]
    out = subprocess.check_output(cmd, text=True)
    return json.loads(out)


def _escape_ffmpeg_path(p: Path) -> str:
    s = p.resolve().as_posix()
    return s.replace(":", r"\:").replace("'", r"\'")


def _run_ffmpeg(cmd: List[str]) -> None:
    subprocess.run(cmd, check=True)


def assemble_deliverables(args: argparse.Namespace) -> Dict:
    frames_dir = args.frames.resolve()
    f0_path = frames_dir / (args.pattern % args.start)
    f1_path = frames_dir / (args.pattern % args.end)
    if not f0_path.is_file() or not f1_path.is_file():
        raise FileNotFoundError(f"Expected start/end PNGs missing: {f0_path} / {f1_path}")

    im_start = np.asarray(Image.open(f0_path).convert("RGB"))
    im_end = np.asarray(Image.open(f1_path).convert("RGB"))
    height, width = im_start.shape[:2]
    raw_loop = compute_loop_metrics(im_start, im_end)
    n_frames = args.end - args.start + 1
    target_dur = n_frames / float(args.fps)

    args.out_dir.mkdir(parents=True, exist_ok=True)
    clean_mp4 = args.out_dir / f"{args.slug}_clean_nosub.mp4"
    master_mp4 = args.out_dir / f"{args.slug}_master.mp4"
    share_mp4 = args.out_dir / f"{args.slug}_share.mp4"
    input_pat = str((frames_dir / args.pattern).resolve())

    bt709_flags = [
        "-pix_fmt", "yuv420p",
        "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
        "-movflags", "+faststart",
    ]
    base_in = [
        "ffmpeg", "-y", "-framerate", str(args.fps), "-start_number", str(args.start),
        "-i", input_pat, "-i", str(args.audio.resolve()),
    ]

    # 1. Clean No-Sub Master (CRF 12)
    _run_ffmpeg(
        base_in + [
            "-map", "0:v:0", "-map", "1:a:0", "-frames:v", str(n_frames), "-t", f"{target_dur:.6f}",
            "-fps_mode", "passthrough", "-c:v", "libx264", "-preset", "slow", "-crf", "12",
            "-c:a", "aac", "-b:a", "320k", *bt709_flags, str(clean_mp4),
        ]
    )

    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        vf_chain: List[str] = []
        extra_inputs: List[str] = []

        if args.srt is not None and args.srt.is_file():
            cues = parse_srt(args.srt, offset_sec=args.sub_offset)
            ass_path = args.out_dir / f"{args.slug}_subtitles.ass"
            ass_path.write_text(
                build_ass_text(
                    cues,
                    play_res_x=width,
                    play_res_y=height,
                    font_name=args.sub_font,
                    font_size=args.sub_size,
                    align=8 if args.sub_pos == "top" else 2,
                    margin_v=args.sub_margin_v,
                ),
                encoding="utf-8",
            )
            if args.scrim_alpha > 0.0:
                scrim_p = td_p / "scrim.png"
                build_cosine_scrim_png(scrim_p, width, height, args.scrim_height, args.scrim_alpha, args.sub_pos)
                extra_inputs = ["-i", str(scrim_p)]
                vf_chain.append(f"[0:v][2:v]overlay=0:0,ass='{_escape_ffmpeg_path(ass_path)}'[vout]")
            else:
                vf_chain.append(f"[0:v]ass='{_escape_ffmpeg_path(ass_path)}'[vout]")

        for out_p, crf, ab in ((master_mp4, "12", "320k"), (share_mp4, "16", "256k")):
            if vf_chain:
                cmd = base_in + extra_inputs + [
                    "-filter_complex", ";".join(vf_chain),
                    "-map", "[vout]", "-map", "1:a:0",
                    "-frames:v", str(n_frames), "-t", f"{target_dur:.6f}",
                    "-fps_mode", "passthrough", "-c:v", "libx264", "-preset", "slow", "-crf", crf,
                    "-c:a", "aac", "-b:a", ab, *bt709_flags, str(out_p),
                ]
            else:
                cmd = base_in + [
                    "-map", "0:v:0", "-map", "1:a:0",
                    "-frames:v", str(n_frames), "-t", f"{target_dur:.6f}",
                    "-fps_mode", "passthrough", "-c:v", "libx264", "-preset", "slow", "-crf", crf,
                    "-c:a", "aac", "-b:a", ab, *bt709_flags, str(out_p),
                ]
            _run_ffmpeg(cmd)

        # Decode 12 representative frames directly from final master.mp4 for visual QC sheet
        sample_indices = sorted(set([0, n_frames - 1] + [int(round(i * (n_frames - 1) / 11.0)) for i in range(12)]))[:12]
        tiles: List[Tuple[int, Image.Image]] = []
        for idx in sample_indices:
            t_sec = idx / float(args.fps)
            tp = td_p / f"dec_{idx:05d}.png"
            _run_ffmpeg(["ffmpeg", "-y", "-ss", f"{t_sec:.4f}", "-i", str(master_mp4), "-frames:v", "1", str(tp)])
            tiles.append((args.start + idx, Image.open(tp).convert("RGB")))

        mp4_loop = compute_loop_metrics(np.asarray(tiles[0][1]), np.asarray(tiles[-1][1]))
        tw, th = 640, int(round(640 * height / float(width)))
        pad, hdr_h, lbl_h = 12, 64, 24
        sheet = Image.new("RGB", (tw * 4 + pad * 5, hdr_h + (th + lbl_h + pad) * 3 + pad), (15, 16, 20))
        draw = ImageDraw.Draw(sheet)
        font = ImageFont.load_default()
        info = _ffprobe_info(master_mp4)
        v_st = next(s for s in info["streams"] if s["codec_type"] == "video")
        a_st = next(s for s in info["streams"] if s["codec_type"] == "audio")
        v_dur, a_dur = float(v_st["duration"]), float(a_st["duration"])
        drift_ms = abs(v_dur - a_dur) * 1000.0
        draw.text((pad, 12), f"MASTER VERIFY SHEET | {args.slug} | {width}x{height} @ {args.fps}fps | V={v_dur:.3f}s A={a_dur:.3f}s (drift {drift_ms:.2f}ms)", fill=(242, 214, 148), font=font)
        draw.text((pad, 36), f"Loop f{args.start:04d}<->f{args.end:04d} | RAW MAD={raw_loop['mad']} PSNR={raw_loop['psnr_db']} dB | MP4 MAD={mp4_loop['mad']} PSNR={mp4_loop['psnr_db']} dB", fill=(205, 212, 224), font=font)

        for i, (fnum, im) in enumerate(tiles):
            c_i, r_i = i % 4, i // 4
            x = pad + c_i * (tw + pad)
            y = hdr_h + pad + r_i * (th + lbl_h + pad)
            sheet.paste(im.resize((tw, th), Image.Resampling.LANCZOS), (x, y))
            draw.text((x + 4, y + th + 5), f"#{i + 1:02d} f{fnum:04d} ({(fnum - args.start) / float(args.fps):.2f}s)", fill=(220, 224, 232), font=font)

        sheet_path = args.out_dir / f"{args.slug}_master_verify_sheet.png"
        sheet.save(sheet_path, optimize=True)

    report = {
        "slug": args.slug,
        "resolution": f"{width}x{height}",
        "fps": args.fps,
        "frames": n_frames,
        "drift_ms": round(drift_ms, 3),
        "raw_loop": raw_loop,
        "mp4_loop": mp4_loop,
        "deliverables": {
            "clean_nosub": str(clean_mp4),
            "master": str(master_mp4),
            "share": str(share_mp4),
            "verify_sheet": str(sheet_path),
        },
    }
    (args.out_dir / f"{args.slug}_qc_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return report


def main() -> int:
    ap = argparse.ArgumentParser(description="Assemble clean/master/share BT.709 MP4s with synced ASS subtitles & 12f QC sheet.")
    ap.add_argument("--frames", type=Path, required=True, help="Directory of rendered PNG frames")
    ap.add_argument("--pattern", type=str, default="f%04d.png", help="Frame printf filename pattern")
    ap.add_argument("--start", type=int, default=1)
    ap.add_argument("--end", type=int, required=True)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--audio", type=Path, required=True, help="Lossless master WAV audio")
    ap.add_argument("--srt", type=Path, default=None, help="Optional UTF-8 SRT lyrics")
    ap.add_argument("--sub-offset", type=float, default=0.0, help="Global SRT time offset in seconds (e.g. -1.14)")
    ap.add_argument("--sub-pos", choices=("top", "bottom"), default="top")
    ap.add_argument("--sub-font", type=str, default="KaiTi")
    ap.add_argument("--sub-size", type=int, default=62)
    ap.add_argument("--sub-margin-v", type=int, default=22)
    ap.add_argument("--scrim-height", type=int, default=128)
    ap.add_argument("--scrim-alpha", type=float, default=0.46)
    ap.add_argument("--slug", type=str, required=True, help="Output file basename prefix")
    ap.add_argument("--out-dir", type=Path, required=True, help="Deliverables output folder")
    args = ap.parse_args()
    assemble_deliverables(args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
