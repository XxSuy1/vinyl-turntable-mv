#!/usr/bin/env python3
"""Out-of-the-box starter scene builder for a procedural miniature vinyl turntable MV.

Assembles in one headless Blender command:
- Complete parameterized procedural turntable (plinth, platter, anisotropic vinyl, outer ring, gimbal tonearm, desk)
- 3-second unhurried tonearm drop ritual & pixel-exact seamless loop return
- Exact integer-revolution vinyl platter spin
- Real WAV VU meter keyframe baking (if ``--wav`` is supplied) or rhythmic synthetic VU demo curve
- Calibrated nocturnal moonlight + warm front-fill Cycles AgX lighting & orbit camera
- Saves a clean ``.blend`` ready for stage diorama modules and lookdev renders!

Usage:
    blender -b --python starter_scene.py -- \
        --out ./starter_turntable.blend \
        --title "MIDNIGHT GROOVE" --watermark "STUDIO" \
        --frames 300 --fps 30 [--wav ./song.wav] [--render-preview ./preview.png]
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

import bpy

_THIS_DIR = Path(__file__).resolve().parent
_SCRIPTS_DIR = _THIS_DIR.parents[2] / "scripts"
for _p in (_THIS_DIR.parent, _SCRIPTS_DIR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from turntable_kit.anim_helpers import (  # noqa: E402
    animate_platter_spin,
    animate_tonearm_loop,
    key_prop,
    set_interp,
    setup_night_lighting,
    setup_orbit_camera,
)
from turntable_kit.primitives import set_collection  # noqa: E402
from turntable_kit.turntable_hardware import build_turntable  # noqa: E402
from vu_meter_baker import bake_vu_meter  # noqa: E402


def parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser(description="Build a ready-to-animate procedural turntable starter .blend.")
    ap.add_argument("--out", type=Path, required=True, help="Output .blend path")
    ap.add_argument("--title", type=str, default="VINYL STAGE", help="Front plaque embossed text")
    ap.add_argument("--watermark", type=str, default="STUDIO", help="Right maker badge text")
    ap.add_argument("--font", type=Path, default=None, help="Optional TTF/OTF font file (supports CJK/custom serif)")
    ap.add_argument("--wav", type=Path, default=None, help="Optional PCM WAV to bake real 16-bar VU meter")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--frames", type=int, default=300, help="Total loop length in frames (default: 300 = 10s @ 30fps)")
    ap.add_argument("--no-stage-ring", action="store_true", help="Omit outer 8-sector stage ring")
    ap.add_argument("--render-preview", type=Path, default=None, help="Optional preview PNG path (renders mid-frame)")
    ap.add_argument("--preview-samples", type=int, default=32)
    return ap.parse_args(argv)


def bake_synthetic_vu_demo(led_bars: list, frame_start: int, drop_frame: int, lift_start: int, frame_end: int) -> None:
    """Fallback rhythmic VU animation when no WAV is provided, dark before drop and after lift."""
    n_bars = len(led_bars)
    for f in range(frame_start, frame_end + 1, 2):
        if f < drop_frame or f > lift_start:
            level = 0.0
        else:
            t = (f - drop_frame) / 30.0
            beat = 0.5 + 0.5 * math.sin(2.0 * math.pi * 1.5 * t)
            swell = 0.55 + 0.45 * math.sin(2.0 * math.pi * 0.25 * t)
            level = min(1.0, max(0.08, 0.22 + 0.78 * (beat ** 1.6) * swell))
        active = level * n_bars
        for bi, bar in enumerate(led_bars):
            val = max(0.0, min(1.0, active - bi)) if level > 0.0 else 0.0
            bar.color = (val, 1.0, 1.0, 1.0)
            bar.keyframe_insert("color", index=0, frame=f)
    for bar in led_bars:
        key_prop(bar, "color", frame_start, (0.0, 1.0, 1.0, 1.0))
        key_prop(bar, "color", frame_end, (0.0, 1.0, 1.0, 1.0))
        set_interp(bar, "color", "LINEAR", handle=None)


def main() -> int:
    args = parse_args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    S = bpy.context.scene
    S.render.fps = args.fps
    S.frame_start = 1
    S.frame_end = max(120, args.frames)
    S.render.resolution_x = 1920
    S.render.resolution_y = 1080
    S.render.resolution_percentage = 100

    col = bpy.data.collections.new("Turntable_Hardware")
    S.collection.children.link(col)
    set_collection(col)

    tt = build_turntable(
        name="TT",
        plaque_text=args.title,
        watermark_text=args.watermark,
        font_path=args.font,
        include_stage_ring=not args.no_stage_ring,
        include_desk=True,
    )

    drop_frame = min(84, S.frame_end // 3)
    lift_start = max(drop_frame + 30, S.frame_end - 30)
    animate_tonearm_loop(
        tt["arm"],
        frame_start=S.frame_start,
        frame_end=S.frame_end,
        drop_frame=drop_frame,
        lift_start=lift_start,
    )
    animate_platter_spin(
        tt["platter"]["vinyl_disc"],
        frame_start=S.frame_start,
        spin_start=drop_frame,
        spin_stop=lift_start - 4,
        frame_end=S.frame_end,
        revolutions=max(1, round((lift_start - drop_frame) / (args.fps * 3.0))),
    )

    led_bars = tt["plinth"]["led_bars"]
    if args.wav is not None and args.wav.is_file():
        bake_vu_meter(
            led_bars,
            wav_path=args.wav,
            frame_start=S.frame_start,
            frame_end=S.frame_end,
            fps=float(args.fps),
            lead_in_zero_until=drop_frame - 4,
            fade_in_frames=8,
            fade_out_start=lift_start - 8,
            fade_out_frames=6,
        )
    else:
        bake_synthetic_vu_demo(led_bars, S.frame_start, drop_frame, lift_start, S.frame_end)

    setup_night_lighting(S, col=col)
    setup_orbit_camera(S, col=col)

    # Pick a lively peak VU frame during playback for the preview render
    preview_frame = min(lift_start - 4, drop_frame + 26)
    S.frame_set(preview_frame)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.out.resolve()), compress=True)
    print(f"[starter_scene] Saved starter scene -> {args.out.resolve()}")

    if args.render_preview is not None:
        S.cycles.samples = args.preview_samples
        S.render.resolution_x = 1280
        S.render.resolution_y = 720
        S.render.image_settings.file_format = "PNG"
        args.render_preview.parent.mkdir(parents=True, exist_ok=True)
        S.render.filepath = str(args.render_preview.resolve())
        bpy.ops.render.render(write_still=True)
        print(f"[starter_scene] Rendered preview -> {args.render_preview.resolve()}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
