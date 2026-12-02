#!/usr/bin/env python3
"""Headless Cycles Lookdev Studio for calibrating turntable materials and hero assets.

Renders two standardized QA checks on a seamless studio cyclorama:
1. ``materials`` — 10-material calibration ball grid under neutral light.
2. ``turntable`` — Hero 3/4 night view + macro tonearm/VU close-up + neutral geometry audit.

Usage:
    blender -b --python lookdev_studio.py -- --target turntable --out ./lookdev_out --samples 48
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

# Allow direct execution from anywhere
_THIS_DIR = Path(__file__).resolve().parent
if str(_THIS_DIR.parent) not in sys.path:
    sys.path.insert(0, str(_THIS_DIR.parent))

from turntable_kit.primitives import box, obj_from_bm, set_collection, sphere  # noqa: E402
from turntable_kit.turntable_hardware import (  # noqa: E402
    DEFAULT_COORDS,
    build_hardware_materials,
    build_turntable,
)


def parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser(description="Headless Cycles Lookdev Studio QA renderer.")
    ap.add_argument("--target", choices=("all", "materials", "turntable"), default="turntable")
    ap.add_argument("--out", type=Path, default=Path("./lookdev_out"))
    ap.add_argument("--samples", type=int, default=48)
    ap.add_argument("--res", type=int, default=1080, help="Square base resolution (default: 1080)")
    ap.add_argument("--title", type=str, default="VINYL STAGE")
    ap.add_argument("--watermark", type=str, default="STUDIO")
    return ap.parse_args(argv)


def reset_studio_scene(samples: int):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    S = bpy.context.scene
    S.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    device_set = False
    for backend in ("OPTIX", "CUDA", "HIP", "METAL"):
        try:
            prefs.compute_device_type = backend
            prefs.get_devices()
            gpus = [d for d in prefs.devices if d.type == backend]
            if gpus:
                for d in prefs.devices:
                    d.use = (d.type == backend)
                S.cycles.device = "GPU"
                device_set = True
                break
        except Exception:
            pass
    if not device_set:
        S.cycles.device = "CPU"

    S.cycles.samples = samples
    S.cycles.use_adaptive_sampling = True
    S.cycles.adaptive_threshold = 0.018
    S.cycles.use_denoising = True
    S.cycles.denoiser = "OPENIMAGEDENOISE"
    if hasattr(S.cycles, "denoising_use_gpu"):
        S.cycles.denoising_use_gpu = device_set
    S.render.image_settings.file_format = "PNG"
    try:
        S.view_settings.view_transform = "AgX"
        S.view_settings.look = "AgX - Punchy"
    except Exception:
        S.view_settings.view_transform = "Filmic"
    S.view_settings.exposure = -0.25
    set_collection(S.collection)
    return S


def build_cyclorama(S, dark: bool = True, z_floor: float = 0.0):
    bm = bmesh.new()
    w = 6.0
    pts = [(-3.0 + 5.2 * k / 8.0, z_floor) for k in range(9)]
    r = 1.6
    for k in range(1, 13):
        a = -math.pi * 0.5 + (math.pi * 0.5) * k / 12.0
        pts.append((2.2 + r * math.cos(a + math.pi * 0.5), z_floor + r + r * math.sin(a)))
    pts.append((2.2 + r, z_floor + 5.0))
    rows = [(bm.verts.new((-w, y, z)), bm.verts.new((w, y, z))) for y, z in pts]
    for a, b in zip(rows, rows[1:]):
        bm.faces.new((a[0], a[1], b[1], b[0]))
    me = bpy.data.meshes.new("Studio_Cyc")
    bm.to_mesh(me)
    bm.free()
    for pl in me.polygons:
        pl.use_smooth = True
    o = bpy.data.objects.new("Studio_Cyc", me)
    S.collection.objects.link(o)

    m = bpy.data.materials.new("Studio_CycMat")
    m.use_nodes = True
    p = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    if dark:
        p.inputs["Base Color"].default_value = (0.014, 0.019, 0.036, 1.0)
        p.inputs["Roughness"].default_value = 0.58
    else:
        p.inputs["Base Color"].default_value = (0.14, 0.145, 0.16, 1.0)
        p.inputs["Roughness"].default_value = 0.80
    me.materials.append(m)
    return o


def set_studio_lights(S, mode: str = "night"):
    for o in [o for o in bpy.data.objects if o.type == "LIGHT"]:
        bpy.data.objects.remove(o, do_unlink=True)
    w = S.world or bpy.data.worlds.new("Studio_World")
    w.use_nodes = True
    S.world = w
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")

    def area(name, loc, tgt, energy, color, size):
        ld = bpy.data.lights.new(name, "AREA")
        ld.energy = energy
        ld.color = color
        ld.size = size
        lo = bpy.data.objects.new(name, ld)
        S.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        return lo

    if mode == "night":
        S.view_settings.exposure = -0.15
        bg.inputs["Color"].default_value = (0.012, 0.018, 0.044, 1.0)
        bg.inputs["Strength"].default_value = 0.35
        area("Key_Moon", (-2.2, -2.4, 2.4), (0, 0, 0.0), 85.0, (0.64, 0.78, 1.0), 1.8)
        area("Rim_Moon", (1.6, 2.4, 2.3), (0, 0, 0.0), 180.0, (0.50, 0.80, 1.0), 1.5)
        area("Fill_Front", (0.2, -2.8, 0.3), (0, -1.2, -0.15), 42.0, (1.0, 0.92, 0.82), 1.8)
    else:
        S.view_settings.exposure = -0.35
        bg.inputs["Color"].default_value = (0.12, 0.125, 0.14, 1.0)
        bg.inputs["Strength"].default_value = 0.55
        area("Key_Neutral", (-2.2, -2.4, 2.6), (0, 0, 0.0), 140.0, (1.0, 0.97, 0.92), 2.0)
        area("Fill_Neutral", (2.4, -2.0, 1.4), (0, 0, 0.0), 55.0, (0.86, 0.92, 1.0), 2.2)
        area("Rim_Neutral", (1.2, 2.5, 2.4), (0, 0, 0.0), 110.0, (0.95, 0.98, 1.0), 1.8)


def setup_studio_cam(S, loc, tgt, lens=55, fstop=4.0, use_dof=True):
    cd = bpy.data.cameras.get("Studio_Cam") or bpy.data.cameras.new("Studio_Cam")
    cd.lens = lens
    cd.sensor_width = 36.0
    cd.clip_start = 0.01
    cd.clip_end = 100.0
    cd.dof.use_dof = use_dof
    cd.dof.aperture_fstop = fstop
    cam = bpy.data.objects.get("Studio_Cam") or bpy.data.objects.new("Studio_Cam", cd)
    if cam.name not in S.collection.objects:
        S.collection.objects.link(cam)
    cam.location = loc
    cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    cd.dof.focus_distance = (Vector(loc) - Vector(tgt)).length
    S.camera = cam
    return cam


def render_still(S, out_dir: Path, filename: str, rx: int, ry: int):
    S.render.resolution_x = rx
    S.render.resolution_y = ry
    S.render.resolution_percentage = 100
    fp = out_dir / filename
    S.render.filepath = str(fp)
    bpy.ops.render.render(write_still=True)
    print(f"[lookdev] rendered -> {fp}")


def run_material_board(out_dir: Path, samples: int):
    S = reset_studio_scene(samples)
    build_cyclorama(S, dark=False, z_floor=0.0)
    set_studio_lights(S, "neutral")
    M = build_hardware_materials(prefix="LD_")
    keys = [
        "obsidian_lacquer", "dark_rosewood", "antique_bronze", "brushed_bronze", "inlaid_gold",
        "dark_slate", "crimson_lacquer", "jade", "vinyl_grooves", "matte_stage",
    ]
    for idx, k in enumerate(keys):
        r, c = divmod(idx, 5)
        x = (c - 2.0) * 0.28
        y = 0.18 if r == 0 else -0.16
        z0 = 0.06 if r == 0 else 0.0
        bm = bmesh.new()
        box(bm, (0, 0, 0), (0.15, 0.15, 0.048), mi=0)
        box(bm, (0, 0, 0.048), (0.11, 0.11, 0.024), mi=0)
        sphere(bm, (0, 0, 0.132), 0.068, mi=0, seg=32)
        o = obj_from_bm(f"MatBall_{k}", bm, [M[k]], bevel=0.002, smooth=True)
        o.location = (x, y, z0)
    setup_studio_cam(S, (0.0, -2.15, 1.05), (0.0, 0.02, 0.12), lens=54, fstop=8.0, use_dof=False)
    render_still(S, out_dir, "lookdev_materials_neutral.png", 1440, 760)


def run_turntable_qa(out_dir: Path, samples: int, res: int, title: str, watermark: str):
    S = reset_studio_scene(samples)
    cyc = build_cyclorama(S, dark=True, z_floor=DEFAULT_COORDS["z_floor"])
    set_studio_lights(S, "night")
    build_turntable(plaque_text=title, watermark_text=watermark, include_desk=False)

    # 1. Hero 3/4 night shot
    setup_studio_cam(S, (2.3, -4.3, 1.85), (0.0, -0.05, -0.12), lens=44, fstop=3.5, use_dof=True)
    render_still(S, out_dir, "lookdev_turntable_night.png", int(res * 16 / 9), res)

    # 2. Macro close-up on front VU bay + corner controls
    setup_studio_cam(S, (1.45, -2.75, 0.35), (0.55, -1.05, -0.16), lens=65, fstop=3.2, use_dof=True)
    render_still(S, out_dir, "lookdev_turntable_macro_vu.png", res, int(res * 0.7))

    # 3. Neutral geometry inspection
    p_cyc = next(n for n in cyc.data.materials[0].node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    p_cyc.inputs["Base Color"].default_value = (0.14, 0.145, 0.16, 1.0)
    set_studio_lights(S, "neutral")
    setup_studio_cam(S, (2.3, -4.3, 1.85), (0.0, -0.05, -0.12), lens=44, fstop=6.3, use_dof=False)
    render_still(S, out_dir, "lookdev_turntable_neutral.png", int(res * 16 / 9), res)


def main() -> int:
    args = parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    if args.target in ("all", "materials"):
        run_material_board(args.out, args.samples)
    if args.target in ("all", "turntable"):
        run_turntable_qa(args.out, args.samples, args.res, args.title, args.watermark)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
