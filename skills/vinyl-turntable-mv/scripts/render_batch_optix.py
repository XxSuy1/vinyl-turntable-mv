#!/usr/bin/env python3
"""Universal resumable Blender 5.x Cycles OptiX/CUDA/CPU batch renderer.

Key production safeguards distilled from multi-machine turntable MV rendering:
- Auto-selects GPU compute backend in order: OPTIX -> CUDA -> HIP -> METAL -> CPU.
- Uses ``OPENIMAGEDENOISE`` with ``denoising_use_gpu = True`` by default (avoids
  missing ``nvoptix.bin`` crashes in headless Linux GPU containers while matching
  local OptiX denoiser quality).
- Sets ``scene.render.use_persistent_data = True`` (Blender 5.x API location).
- Resumable: skips existing valid PNG frames above ``--min-bytes`` (default 10 KB).
- Atomic writes via ``.tmp`` rename + optional ``--stop-file`` graceful shutdown.
- Supports ``--probe`` mode to render 3 verification frames (start, middle, end)
  before committing compute to a full sequence.

Usage:
    blender -b scene_cloud.blend --python render_batch_optix.py -- \
        --start 1 --end 300 --out ./frames --samples 96 --res 1920x1080
"""

from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path

import bpy


def parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser(description="Resumable Cycles GPU/CPU batch renderer.")
    ap.add_argument("--start", type=int, required=True, help="Start frame (inclusive)")
    ap.add_argument("--end", type=int, required=True, help="End frame (inclusive)")
    ap.add_argument("--out", type=Path, required=True, help="Output directory for PNG frames")
    ap.add_argument("--scene", type=str, default="", help="Scene name (default: active scene)")
    ap.add_argument("--samples", type=int, default=96)
    ap.add_argument("--adaptive-threshold", type=float, default=0.015)
    ap.add_argument("--res", type=str, default="", help="Override resolution WxH (e.g. 1920x1080)")
    ap.add_argument("--denoiser", choices=("OPENIMAGEDENOISE", "OPTIX", "NONE"), default="OPENIMAGEDENOISE")
    ap.add_argument("--device", choices=("AUTO", "OPTIX", "CUDA", "CPU"), default="AUTO")
    ap.add_argument("--min-bytes", type=int, default=10240, help="Skip existing PNG larger than this")
    ap.add_argument("--stop-file", type=Path, default=None, help="Create this file to stop gracefully")
    ap.add_argument("--probe", action="store_true", help="Render only 3 probe frames: start, mid, end")
    ap.add_argument("--prefix", type=str, default="frame_", help="Output frame filename prefix")
    return ap.parse_args(argv)


def configure_device(scene, requested: str) -> str:
    if requested == "CPU":
        scene.cycles.device = "CPU"
        return "CPU"

    prefs = bpy.context.preferences.addons["cycles"].preferences
    order = [requested] if requested in ("OPTIX", "CUDA") else ["OPTIX", "CUDA", "HIP", "METAL"]
    for backend in order:
        try:
            prefs.compute_device_type = backend
            prefs.get_devices()
            gpus = [d for d in prefs.devices if d.type == backend]
            if gpus:
                for d in prefs.devices:
                    d.use = (d.type == backend)
                scene.cycles.device = "GPU"
                return backend
        except Exception as exc:
            print(f"[render] Backend {backend} unavailable: {exc}", flush=True)

    scene.cycles.device = "CPU"
    return "CPU"


def main() -> int:
    args = parse_args()
    scene = bpy.data.scenes.get(args.scene) if args.scene else bpy.context.scene
    if scene is None:
        raise RuntimeError(f"Scene not found: {args.scene}")

    scene.render.engine = "CYCLES"
    backend = configure_device(scene, args.device)

    scene.cycles.samples = args.samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = args.adaptive_threshold
    scene.render.use_persistent_data = True

    if args.denoiser == "NONE":
        scene.cycles.use_denoising = False
    else:
        scene.cycles.use_denoising = True
        try:
            scene.cycles.denoiser = args.denoiser
        except Exception:
            scene.cycles.denoiser = "OPENIMAGEDENOISE"
        if hasattr(scene.cycles, "denoising_use_gpu"):
            scene.cycles.denoising_use_gpu = (backend != "CPU")

    if args.res:
        w_s, h_s = args.res.lower().split("x")
        scene.render.resolution_x = int(w_s)
        scene.render.resolution_y = int(h_s)
        scene.render.resolution_percentage = 100

    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "8"
    scene.render.image_settings.compression = 15

    args.out.mkdir(parents=True, exist_ok=True)
    if args.probe:
        mid = (args.start + args.end) // 2
        frames = sorted({args.start, mid, args.end})
    else:
        frames = list(range(args.start, args.end + 1))

    print(
        f"[render] backend={backend} denoiser={args.denoiser} "
        f"res={scene.render.resolution_x}x{scene.render.resolution_y} "
        f"samples={args.samples} frames={len(frames)} ({frames[0]}..{frames[-1]})",
        flush=True,
    )

    t0_all = time.time()
    rendered = 0
    skipped = 0

    for idx, fr in enumerate(frames, start=1):
        if args.stop_file is not None and args.stop_file.exists():
            print(f"[render] Stop file detected ({args.stop_file}); exiting cleanly before f{fr}.", flush=True)
            break

        dst = args.out / f"{args.prefix}{fr:04d}.png"
        if dst.exists() and dst.stat().st_size >= args.min_bytes:
            skipped += 1
            continue

        t0 = time.time()
        tmp = args.out / f".tmp_{args.prefix}{fr:04d}.png"
        scene.frame_set(fr)
        scene.render.filepath = str(tmp)
        bpy.ops.render.render(write_still=True, scene=scene.name)

        # Blender may append .png automatically if filepath lacks suffix; handle cleanly
        actual_tmp = tmp if tmp.exists() else Path(str(tmp) + ".png")
        os.replace(actual_tmp, dst)

        rendered += 1
        dt = time.time() - t0
        avg = (time.time() - t0_all) / rendered
        rem = len(frames) - idx
        eta_min = (avg * rem) / 60.0
        print(
            f"[render] f{fr:04d} ({idx}/{len(frames)}) {dt:.2f}s | "
            f"avg {avg:.2f}s/f | ETA {eta_min:.1f} min",
            flush=True,
        )

    print(f"[render] COMPLETE: rendered={rendered}, skipped={skipped}, total={len(frames)}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
