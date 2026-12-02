#!/usr/bin/env python3
"""Pack a Blender scene for deterministic cross-platform / Linux cloud rendering.

Performs the 3-point cloud-pack checklist:
1. Packs all external images and fonts (``bpy.ops.file.pack_all()``) so Windows/macOS
   system fonts and textures never break inside Linux headless containers.
2. Removes Video Sequence Editor (VSE) audio strips (cloud renders frames only;
   lossless audio is muxed deterministically afterwards with FFmpeg).
3. Saves a standalone ``compress=True`` ``.blend`` (typically 50-60% smaller) and
   emits a JSON/stdout pack audit report.

Usage:
    blender -b input.blend --python pack_for_cloud.py -- --out output_cloud.blend
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

import bpy


def parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser(description="Pack .blend for cross-platform cloud rendering.")
    ap.add_argument("--out", type=Path, required=True, help="Output cloud-ready .blend path")
    ap.add_argument("--keep-vse", action="store_true", help="Do not strip VSE sound strips")
    ap.add_argument("--report", type=Path, default=None, help="Optional JSON audit report path")
    return ap.parse_args(argv)


def main() -> int:
    args = parse_args()

    # 1. Pack all external images & fonts
    bpy.ops.file.pack_all()

    packed_images = []
    missing_images = []
    for img in bpy.data.images:
        if img.source == "GENERATED" or img.name in ("Render Result", "Viewer Node"):
            continue
        if img.packed_file is not None:
            packed_images.append(img.name)
        else:
            missing_images.append({"name": img.name, "filepath": img.filepath})

    packed_fonts = []
    unpacked_fonts = []
    for fnt in bpy.data.fonts:
        if fnt.name == "Bfont Regular" or not fnt.filepath or fnt.filepath == "<builtin>":
            continue
        if fnt.packed_file is not None:
            packed_fonts.append(fnt.name)
        else:
            unpacked_fonts.append({"name": fnt.name, "filepath": fnt.filepath})

    # 2. Strip VSE sound strips unless --keep-vse
    removed_sounds = 0
    if not args.keep_vse:
        for sc in bpy.data.scenes:
            se = sc.sequence_editor
            if not se:
                continue
            strips = getattr(se, "strips_all", None) or getattr(se, "sequences_all", [])
            seq_coll = getattr(se, "strips", None) or getattr(se, "sequences", None)
            if seq_coll is None:
                continue
            for st in list(strips):
                if getattr(st, "type", "") == "SOUND":
                    seq_coll.remove(st)
                    removed_sounds += 1

    # 3. Save compressed .blend
    out_path = args.out.resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out_path), compress=True, copy=True)

    size_mb = round(os.path.getsize(out_path) / (1024 * 1024), 2)
    report = {
        "output": str(out_path),
        "size_mb": size_mb,
        "packed_images_count": len(packed_images),
        "missing_images": missing_images,
        "packed_fonts_count": len(packed_fonts),
        "unpacked_fonts": unpacked_fonts,
        "removed_vse_sound_strips": removed_sounds,
        "ok": (len(missing_images) == 0 and len(unpacked_fonts) == 0),
    }

    print(
        f"[pack_for_cloud] Saved {out_path.name} ({size_mb} MB) | "
        f"images={len(packed_images)} (missing={len(missing_images)}) | "
        f"fonts={len(packed_fonts)} (unpacked={len(unpacked_fonts)}) | "
        f"vse_sounds_removed={removed_sounds}"
    )
    if missing_images or unpacked_fonts:
        print("[pack_for_cloud] WARNING: Some assets were not packed:", json.dumps(report, indent=2))

    if args.report is not None:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    return 0 if report["ok"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
