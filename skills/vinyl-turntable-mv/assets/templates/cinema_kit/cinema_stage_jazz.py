#!/usr/bin/env python3
"""8-Camera, 3-Act Transforming Miniature Jazz Stage & Beat-Reactive Director's Cut Starter.

100% procedural Cycles AgX Blender 5.x (4.x compatible) template distilled from a 3,000-frame
2K30 production — requires zero external textures, fonts, or portraits:
- Act 1 (Cabaret Ballroom): Mirror checkerboard floor, crimson velvet booths, candlelit brass
  tables, vintage chrome microphone & pulsing concentric acoustic halos.
- Act 2 (Unfolding Doors): 4-panel mahogany & frosted begonia-glass bi-fold doors swinging
  8 deg -> 78 deg to reveal an open-lid grand piano, double bass & rising luminous notes.
- Act 3 (Chandelier Climax): Descending 2-tier counter-rotating crystal chandelier, articulated
  waltzing couple with climax dip, triple rose-gold tango ribbons, floating crystal candle orbs
  & rose petals — seamlessly dissolving back to an empty dark vinyl well at frame_end.
- 8 balanced independent cameras switched cleanly via ``scene.timeline_markers`` (zero Motion
  Blur cut-smear) + 3-band beat-reactive scene lighting (low/mid/high energy JSON or demo curve).

Usage:
    blender -b --python cinema_stage_jazz.py -- \
        --out ./cinema_jazz_8cam.blend \
        --title "MIDNIGHT JAZZ" --watermark "STUDIO" \
        --frames 600 --fps 30 \
        [--energy ./energy_30fps.json --beats ./beats.json] \
        [--render-showcase ./cinema_edition_2x2.jpg --samples 48]
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path
from typing import Dict, List, Tuple

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

_THIS_DIR = Path(__file__).resolve().parent
if str(_THIS_DIR.parent) not in sys.path:
    sys.path.insert(0, str(_THIS_DIR.parent))

from cinema_kit.cinema_audio_driver import (  # noqa: E402
    bake_scalar_curve,
    bake_transform_curve,
    beat_pulse,
    bind_camera_cuts,
    inject_collection_dissolve,
    lerp,
    load_3band_audio,
    loop_envelope,
    sample_band,
    smoother_step,
)
from cinema_kit.cinema_turntable import (  # noqa: E402
    STAGE_R,
    STAGE_Z,
    add_box,
    add_cyl,
    add_ring,
    add_tube_along_points,
    build_cinema_turntable,
    link_mesh,
    make_collection,
    make_emissive_mat,
    make_pbr_mat,
    setup_cinema_cycles,
    setup_fog_glow_compositor,
)


def parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser(description="Build an 8-camera, 3-act procedural Cinema Edition MV .blend.")
    ap.add_argument("--out", type=Path, required=True, help="Output .blend path")
    ap.add_argument("--title", type=str, default="MIDNIGHT JAZZ", help="Front backlit signbox title")
    ap.add_argument("--watermark", type=str, default="STUDIO", help="Subtle in-scene maker nameplate text")
    ap.add_argument("--frames", type=int, default=600, help="Total loop frames (default: 600 = 20s @ 30fps)")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--bpm", type=float, default=84.0, help="Fallback BPM when no --beats JSON is given")
    ap.add_argument("--energy", type=Path, default=None, help="Optional 3-band energy_30fps.json")
    ap.add_argument("--beats", type=Path, default=None, help="Optional beats.json")
    ap.add_argument("--render-showcase", type=Path, default=None, help="Optional 2x2 4-camera showcase image path")
    ap.add_argument("--samples", type=int, default=48, help="Cycles samples for --render-showcase")
    ap.add_argument("--tile-res", type=str, default="960x540", help="Per-panel resolution WxH for showcase grid")
    return ap.parse_args(argv)


def _set_vis_window(objs: List, f_start: int, f_show: int, f_hide: int, f_end: int) -> None:
    pts = [(f_start, True), (max(f_start, f_show - 1), True), (f_show, False), (f_hide, True), (f_end, True)]
    for obj in objs:
        if obj is None:
            continue
        for prop in ("hide_render", "hide_viewport"):
            for f, hidden in pts:
                setattr(obj, prop, hidden)
                obj.keyframe_insert(prop, frame=float(f))
            ad = getattr(obj, "animation_data", None)
            if ad and ad.action:
                # Set CONSTANT interpolation across 5.x Layered and 4.x legacy actions
                fcs = []
                if hasattr(ad.action, "layers"):
                    for ly in ad.action.layers:
                        for st in ly.strips:
                            for cb in getattr(st, "channelbags", []):
                                fcs.extend(cb.fcurves)
                else:
                    fcs = list(getattr(ad.action, "fcurves", []))
                for fc in fcs:
                    if fc.data_path == prop:
                        for kp in fc.keyframe_points:
                            kp.interpolation = "CONSTANT"


def _add_checkerboard_floor(col, name: str, z_top: float, radius: float, mats) -> object:
    """Build a crisp procedural diamond checkerboard floor clipped inside ``radius``."""
    bm = bmesh.new()
    tile = 0.135
    r_lim = radius - 0.015
    for ix in range(-7, 8):
        for iy in range(-7, 8):
            cx = (ix + 0.5) * tile
            cy = (iy + 0.5) * tile
            # Rotate 45 deg for classic jazz diamond grid
            rx = (cx - cy) * 0.7071
            ry = (cx + cy) * 0.7071
            if math.hypot(rx, ry) + tile * 0.45 > r_lim:
                continue
            mi = 0 if (ix + iy) % 2 == 0 else (2 if (ix * 3 + iy) % 7 == 0 else 1)
            xf = Matrix.Translation((rx, ry, z_top - 0.006)) @ Matrix.Rotation(math.pi * 0.25, 4, "Z")
            add_box(bm, (0, 0, 0), (tile * 0.96, tile * 0.96, 0.012), mi=mi, mat_xform=xf)
    add_ring(bm, (0.0, 0.0), r_lim - 0.02, radius, z_top - 0.014, z_top + 0.004, seg=72, mi_top=3, mi_side=3)
    return link_mesh(col, name, bm, mats, smooth=False)


def _build_stage_s1_cabaret(scene, mats: Dict) -> Dict:
    """Act 1: Jazz checkerboard ballroom, curved crimson booths, candle tables & vintage mic."""
    col = make_collection(scene, "Stage_S1_Cabaret")
    z_fl = STAGE_Z + 0.014
    objs: List = []

    floor = _add_checkerboard_floor(
        col, "S1_Checker_Floor", z_fl, STAGE_R - 0.01,
        [mats["ivory"], mats["ebony"], mats["crimson_tile"], mats["brass"]],
    )
    objs.append(floor)

    # 4 curved crimson velvet cabaret booths & 6 candlelit brass tables along the rear arc
    bm_b = bmesh.new()
    for deg in (28, 66, 114, 152):
        a = math.radians(deg)
        bx, by = 0.60 * math.cos(a), 0.60 * math.sin(a)
        xf = Matrix.Translation((bx, by, z_fl + 0.075)) @ Matrix.Rotation(a + math.pi * 0.5, 4, "Z")
        add_box(bm_b, (0, 0, 0), (0.28, 0.13, 0.14), mi=0, bevel=0.014, mat_xform=xf)
        xf_back = Matrix.Translation((0.66 * math.cos(a), 0.66 * math.sin(a), z_fl + 0.14)) @ Matrix.Rotation(a + math.pi * 0.5, 4, "Z")
        add_box(bm_b, (0, 0, 0), (0.30, 0.045, 0.24), mi=0, bevel=0.010, mat_xform=xf_back)

    for deg in (18, 48, 82, 98, 132, 162):
        a = math.radians(deg)
        tx, ty = 0.44 * math.cos(a), 0.44 * math.sin(a)
        add_cyl(bm_b, (tx, ty, z_fl + 0.06), 0.012, 0.014, 0.12, seg=12, mi=1)
        add_cyl(bm_b, (tx, ty, z_fl + 0.125), 0.068, 0.068, 0.012, seg=20, mi=1)
        add_cyl(bm_b, (tx, ty, z_fl + 0.152), 0.016, 0.020, 0.044, seg=12, mi=2)

    booths = link_mesh(col, "S1_Cabaret_Booths", bm_b, [mats["velvet"], mats["brass"], mats["candle_glow"]], smooth=True)
    objs.append(booths)

    # Vintage chrome standing microphone at center stage + 4 concentric acoustic halo rings
    bm_m = bmesh.new()
    add_cyl(bm_m, (0.0, 0.02, z_fl + 0.012), 0.062, 0.048, 0.024, seg=24, mi=0)
    add_cyl(bm_m, (0.0, 0.02, z_fl + 0.175), 0.008, 0.008, 0.31, seg=14, mi=1)
    ret = bmesh.ops.create_uvsphere(bm_m, u_segments=16, v_segments=12, radius=0.028)
    bmesh.ops.scale(bm_m, vec=(0.85, 0.72, 1.35), verts=ret["verts"])
    bmesh.ops.translate(bm_m, vec=(0.0, 0.02, z_fl + 0.355), verts=ret["verts"])
    for f in {f for v in ret["verts"] for f in v.link_faces}:
        f.material_index = 1
    mic = link_mesh(col, "S1_Vintage_Mic", bm_m, [mats["brass"], mats["chrome"]], smooth=True)
    objs.append(mic)

    halos: List = []
    for hi in range(4):
        bm_h = bmesh.new()
        r_h = 0.12 + hi * 0.085
        pts = [Vector((r_h * math.cos(2 * math.pi * k / 48), r_h * math.sin(2 * math.pi * k / 48), 0.0)) for k in range(49)]
        add_tube_along_points(bm_h, pts, 0.006, seg=8, mi=0, cap=False)
        ho = link_mesh(col, f"S1_HaloRing_{hi}", bm_h, [mats["rose_glow"]], smooth=True, loc=(0.0, 0.02, z_fl + 0.35 + hi * 0.02))
        halos.append(ho)
        objs.append(ho)

    return {"collection": col, "objects": objs, "halos": halos}


def _build_stage_s2_begonia_piano(scene, mats: Dict) -> Dict:
    """Act 2: 4-panel unfolding mahogany begonia-glass doors revealing grand piano & double bass."""
    col = make_collection(scene, "Stage_S2_BegoniaPiano")
    z_fl = STAGE_Z + 0.014
    objs: List = []

    floor = _add_checkerboard_floor(
        col, "S2_Checker_Floor", z_fl, STAGE_R - 0.01,
        [mats["ivory"], mats["ebony"], mats["crimson_tile"], mats["brass"]],
    )
    objs.append(floor)

    # Crimson velvet circular spotlight rug + gilded trim
    bm_rug = bmesh.new()
    add_cyl(bm_rug, (0.0, 0.08, z_fl + 0.006), 0.44, 0.44, 0.010, seg=64, mi=0)
    add_ring(bm_rug, (0.0, 0.08), 0.42, 0.45, z_fl + 0.002, z_fl + 0.012, seg=64, mi_top=1, mi_side=1)
    rug = link_mesh(col, "S2_Spotlight_Rug", bm_rug, [mats["velvet"], mats["brass"]], smooth=True)
    objs.append(rug)

    # 4-panel mahogany + frosted begonia-glass bi-fold doors (rigged outer + inner fold pivots)
    door_h = 0.46
    leaf_w = 0.255
    door_y = -0.34
    pivots: Dict[str, object] = {}

    def _make_door_leaf(dname: str, parent, x_offset: float, sign: float):
        bm_d = bmesh.new()
        cx = sign * leaf_w * 0.5
        # Mahogany perimeter frame + cross mullions
        add_box(bm_d, (cx, 0.0, door_h * 0.5), (leaf_w, 0.024, 0.032), mi=0)  # Mid rail
        add_box(bm_d, (cx, 0.0, 0.025), (leaf_w, 0.026, 0.050), mi=0)         # Bottom rail
        add_box(bm_d, (cx, 0.0, door_h - 0.022), (leaf_w, 0.026, 0.044), mi=0)  # Top rail
        add_box(bm_d, (sign * 0.016, 0.0, door_h * 0.5), (0.032, 0.026, door_h), mi=0)
        add_box(bm_d, (sign * (leaf_w - 0.016), 0.0, door_h * 0.5), (0.032, 0.026, door_h), mi=0)
        # Brass filigree inner lattice
        add_box(bm_d, (cx, 0.0, door_h * 0.5), (0.010, 0.018, door_h - 0.08), mi=1)
        # Warm frosted begonia glass pane
        add_box(bm_d, (cx, 0.0, door_h * 0.52), (leaf_w - 0.055, 0.008, door_h - 0.095), mi=2)
        lo = link_mesh(col, dname, bm_d, [mats["mahogany"], mats["brass"], mats["begonia_glass"]], smooth=False, loc=(x_offset, 0.0, 0.0))
        lo.parent = parent
        objs.append(lo)
        return lo

    for side, sx in (("L", -1.0), ("R", 1.0)):
        p_out = bpy.data.objects.new(f"S2_Door_{side}_OuterPivot", None)
        p_out.location = (sx * (leaf_w * 2.0), door_y, z_fl)
        col.objects.link(p_out)
        _make_door_leaf(f"S2_Door_{side}_OuterLeaf", p_out, 0.0, -sx)

        p_in = bpy.data.objects.new(f"S2_Door_{side}_InnerPivot", None)
        p_in.location = (-sx * leaf_w, 0.0, 0.0)
        p_in.parent = p_out
        col.objects.link(p_in)
        _make_door_leaf(f"S2_Door_{side}_InnerLeaf", p_in, 0.0, -sx)

        pivots[f"{side}_out"] = p_out
        pivots[f"{side}_in"] = p_in

    # Sculpted miniature Black Grand Piano (center-left of rug) + rigged open lid
    piano_root = bpy.data.objects.new("S2_GrandPiano_Root", None)
    piano_root.location = (-0.06, 0.08, z_fl + 0.010)
    piano_root.rotation_euler = (0.0, 0.0, math.radians(-22.0))
    col.objects.link(piano_root)

    bm_p = bmesh.new()
    # Piano curved body approximation (main box + tail lobe) + 3 turned brass-tipped legs + keyboard + bench
    add_box(bm_p, (0.0, 0.0, 0.16), (0.26, 0.30, 0.085), mi=0, bevel=0.010)
    add_cyl(bm_p, (0.03, 0.16, 0.16), 0.115, 0.115, 0.085, seg=28, mi=0)
    # Golden inner harp plate
    add_box(bm_p, (0.0, 0.04, 0.205), (0.21, 0.24, 0.008), mi=1)
    # Keyboard bed & ivory keys
    add_box(bm_p, (0.0, -0.175, 0.142), (0.23, 0.075, 0.032), mi=0, bevel=0.004)
    add_box(bm_p, (0.0, -0.182, 0.162), (0.205, 0.052, 0.010), mi=2)
    # 3 legs + brass pedal lyre
    for lx, ly in ((-0.105, -0.12), (0.105, -0.12), (0.03, 0.22)):
        add_cyl(bm_p, (lx, ly, 0.06), 0.011, 0.015, 0.12, seg=12, mi=0)
        add_cyl(bm_p, (lx, ly, 0.008), 0.013, 0.011, 0.016, seg=12, mi=1)
    add_box(bm_p, (0.0, -0.09, 0.045), (0.045, 0.016, 0.09), mi=1)
    # Piano bench with crimson velvet cushion
    add_box(bm_p, (0.0, -0.29, 0.088), (0.15, 0.072, 0.026), mi=3, bevel=0.005)
    for bx in (-0.062, 0.062):
        for by in (-0.315, -0.265):
            add_cyl(bm_p, (bx, by, 0.042), 0.007, 0.008, 0.084, seg=10, mi=0)
    piano_mesh = link_mesh(col, "S2_GrandPiano_Body", bm_p, [mats["ebony"], mats["brass"], mats["ivory"], mats["velvet"]], smooth=True)
    piano_mesh.parent = piano_root
    objs.append(piano_mesh)

    lid_piv = bpy.data.objects.new("S2_Piano_LidPivot", None)
    lid_piv.location = (-0.125, 0.02, 0.206)
    lid_piv.parent = piano_root
    col.objects.link(lid_piv)
    bm_lid = bmesh.new()
    add_box(bm_lid, (0.125, 0.0, 0.006), (0.255, 0.30, 0.012), mi=0, bevel=0.004)
    add_cyl(bm_lid, (0.155, 0.15, 0.006), 0.112, 0.112, 0.012, seg=24, mi=0)
    lid_mesh = link_mesh(col, "S2_Piano_Lid", bm_lid, [mats["ebony"]], smooth=True)
    lid_mesh.parent = lid_piv
    objs.append(lid_mesh)

    # Upright Double Bass (right of piano)
    bass_piv = bpy.data.objects.new("S2_DoubleBass_Pivot", None)
    bass_piv.location = (0.26, 0.10, z_fl + 0.012)
    bass_piv.rotation_euler = (math.radians(8.0), 0.0, math.radians(18.0))
    col.objects.link(bass_piv)
    bm_db = bmesh.new()
    add_cyl(bm_db, (0.0, 0.0, 0.03), 0.005, 0.005, 0.06, seg=10, mi=1)
    ret_lo = bmesh.ops.create_uvsphere(bm_db, u_segments=18, v_segments=12, radius=0.078)
    bmesh.ops.scale(bm_db, vec=(1.0, 0.45, 1.15), verts=ret_lo["verts"])
    bmesh.ops.translate(bm_db, vec=(0.0, 0.0, 0.135), verts=ret_lo["verts"])
    for f in {f for v in ret_lo["verts"] for f in v.link_faces}:
        f.material_index = 0
    ret_hi = bmesh.ops.create_uvsphere(bm_db, u_segments=16, v_segments=12, radius=0.058)
    bmesh.ops.scale(bm_db, vec=(1.0, 0.45, 1.05), verts=ret_hi["verts"])
    bmesh.ops.translate(bm_db, vec=(0.0, 0.0, 0.255), verts=ret_hi["verts"])
    for f in {f for v in ret_hi["verts"] for f in v.link_faces}:
        f.material_index = 0
    add_box(bm_db, (0.0, -0.018, 0.34), (0.016, 0.014, 0.20), mi=2)
    bass_mesh = link_mesh(col, "S2_DoubleBass", bm_db, [mats["mahogany"], mats["brass"], mats["ebony"]], smooth=True)
    bass_mesh.parent = bass_piv
    objs.append(bass_mesh)

    # Rising luminous golden musical notes
    notes: List = []
    for ni in range(10):
        a = 2.0 * math.pi * ni / 10.0
        bm_n = bmesh.new()
        ret_n = bmesh.ops.create_uvsphere(bm_n, u_segments=10, v_segments=8, radius=0.016)
        bmesh.ops.scale(bm_n, vec=(1.2, 0.7, 0.9), verts=ret_n["verts"])
        add_cyl(bm_n, (0.014, 0.0, 0.032), 0.0035, 0.0035, 0.062, seg=8, mi=0)
        no = link_mesh(
            col, f"S2_MusicNote_{ni:02d}", bm_n, [mats["gold_glow"]], smooth=True,
            loc=(-0.05 + 0.14 * math.cos(a), 0.06 + 0.14 * math.sin(a), z_fl + 0.26 + 0.025 * ni),
        )
        notes.append(no)
        objs.append(no)

    # Warm interior golden stage light behind doors
    ld = bpy.data.lights.new("S2_Interior_WarmSpot", type="POINT")
    ld.energy = 28.0
    ld.color = (1.0, 0.72, 0.34)
    ld.shadow_soft_size = 0.12
    l_s2 = bpy.data.objects.new(ld.name, ld)
    l_s2.location = (0.0, 0.12, z_fl + 0.42)
    col.objects.link(l_s2)
    objs.append(l_s2)

    return {
        "collection": col,
        "objects": objs,
        "door_pivots": pivots,
        "piano_lid": lid_piv,
        "double_bass": bass_piv,
        "notes": notes,
        "warm_light": l_s2,
    }


def _build_stage_s3_chandelier_waltz(scene, mats: Dict) -> Dict:
    """Act 3: Descending 2-tier crystal chandelier, waltzing couple, tango ribbons & candle orbs."""
    col = make_collection(scene, "Stage_S3_ChandelierWaltz")
    z_fl = STAGE_Z + 0.014
    objs: List = []

    floor = _add_checkerboard_floor(
        col, "S3_Checker_Floor", z_fl, STAGE_R - 0.01,
        [mats["ivory"], mats["ebony"], mats["crimson_tile"], mats["brass"]],
    )
    objs.append(floor)

    # Luminous floor pulse rings + gilded dome cradle spanning the ballroom
    bm_frame = bmesh.new()
    for r_ring, mi in ((0.22, 1), (0.38, 2), (0.56, 1)):
        pts = [Vector((r_ring * math.cos(2 * math.pi * k / 64), r_ring * math.sin(2 * math.pi * k / 64), z_fl + 0.008)) for k in range(65)]
        add_tube_along_points(bm_frame, pts, 0.007, seg=8, mi=mi, cap=False)

    # Iconic single gilded transverse arch rib supporting the chandelier (unobstructed front sightline!)
    rib_pts = []
    for i in range(29):
        u = -1.0 + 2.0 * i / 28.0
        x = u * 0.73
        z = z_fl + 0.78 * (1.0 - u * u)
        rib_pts.append(Vector((x, 0.0, z)))
    add_tube_along_points(bm_frame, rib_pts, 0.012, seg=10, mi=0)
    frame_obj = link_mesh(col, "S3_Ballroom_Canopy", bm_frame, [mats["brass"], mats["gold_glow"], mats["rose_glow"]], smooth=True)
    objs.append(frame_obj)

    # Descending 2-tier counter-rotating Crystal Chandelier
    chand_root = bpy.data.objects.new("S3_Chandelier_Root", None)
    chand_root.location = (0.0, 0.0, z_fl + 0.60)
    col.objects.link(chand_root)

    def _make_tier(tname: str, z_off: float, radius: float, n_prisms: int):
        piv = bpy.data.objects.new(tname, None)
        piv.location = (0.0, 0.0, z_off)
        piv.parent = chand_root
        col.objects.link(piv)
        bm_t = bmesh.new()
        pts = [Vector((radius * math.cos(2 * math.pi * k / 48), radius * math.sin(2 * math.pi * k / 48), 0.0)) for k in range(49)]
        add_tube_along_points(bm_t, pts, 0.010, seg=10, mi=0, cap=False)
        for k in range(n_prisms):
            a = 2.0 * math.pi * k / n_prisms
            px, py = radius * math.cos(a), radius * math.sin(a)
            # Small candle bulb on top + diamond crystal prism hanging below
            add_cyl(bm_t, (px, py, 0.025), 0.008, 0.005, 0.036, seg=8, mi=1)
            ret = bmesh.ops.create_cone(bm_t, cap_ends=True, segments=6, radius1=0.014, radius2=0.002, depth=0.062)
            bmesh.ops.translate(bm_t, vec=(px, py, -0.042), verts=ret["verts"])
            for f in {f for v in ret["verts"] for f in v.link_faces}:
                f.material_index = 2
        mo = link_mesh(col, tname + "_Mesh", bm_t, [mats["brass"], mats["candle_glow"], mats["crystal"]], smooth=True)
        mo.parent = piv
        objs.append(mo)
        return piv

    tier_upper = _make_tier("S3_Chandelier_Upper", 0.02, 0.24, 12)
    tier_lower = _make_tier("S3_Chandelier_Lower", -0.075, 0.145, 8)

    # Chandelier central warm point light
    ld_ch = bpy.data.lights.new("S3_Chandelier_Light", type="POINT")
    ld_ch.energy = 38.0
    ld_ch.color = (1.0, 0.86, 0.62)
    ld_ch.shadow_soft_size = 0.09
    chand_light = bpy.data.objects.new(ld_ch.name, ld_ch)
    chand_light.location = (0.0, 0.0, -0.04)
    chand_light.parent = chand_root
    col.objects.link(chand_light)
    objs.append(chand_light)

    # Articulated Stylized Waltzing Couple (Silver-tux lead + Crimson-gown follow)
    couple_root = bpy.data.objects.new("S3_Couple_Root", None)
    couple_root.location = (0.0, 0.0, z_fl)
    col.objects.link(couple_root)

    bm_lead = bmesh.new()
    add_cyl(bm_lead, (-0.018, 0.0, 0.06), 0.012, 0.014, 0.12, seg=12, mi=0)
    add_cyl(bm_lead, (0.018, 0.0, 0.06), 0.012, 0.014, 0.12, seg=12, mi=0)
    add_cyl(bm_lead, (0.0, 0.0, 0.165), 0.024, 0.034, 0.105, seg=16, mi=0)
    ret_h = bmesh.ops.create_uvsphere(bm_lead, u_segments=14, v_segments=10, radius=0.024)
    bmesh.ops.translate(bm_lead, vec=(0.0, 0.0, 0.245), verts=ret_h["verts"])
    for f in {f for v in ret_h["verts"] for f in v.link_faces}:
        f.material_index = 1
    lead_obj = link_mesh(col, "S3_Dancer_Lead", bm_lead, [mats["chrome"], mats["ivory"]], smooth=True, loc=(-0.038, 0.0, 0.0))
    lead_obj.parent = couple_root
    objs.append(lead_obj)

    follow_piv = bpy.data.objects.new("S3_Dancer_FollowDipPivot", None)
    follow_piv.location = (0.038, 0.0, 0.0)
    follow_piv.parent = couple_root
    col.objects.link(follow_piv)

    bm_fol = bmesh.new()
    # Sculpted flared crimson evening gown + ivory bodice & head
    add_cyl(bm_fol, (0.0, 0.0, 0.068), 0.072, 0.024, 0.136, seg=24, mi=0)
    add_cyl(bm_fol, (0.0, 0.0, 0.165), 0.022, 0.026, 0.072, seg=16, mi=1)
    ret_fh = bmesh.ops.create_uvsphere(bm_fol, u_segments=14, v_segments=10, radius=0.022)
    bmesh.ops.translate(bm_fol, vec=(0.0, 0.0, 0.228), verts=ret_fh["verts"])
    for f in {f for v in ret_fh["verts"] for f in v.link_faces}:
        f.material_index = 1
    fol_obj = link_mesh(col, "S3_Dancer_Follow", bm_fol, [mats["crimson_gown"], mats["ivory"]], smooth=True)
    fol_obj.parent = follow_piv
    objs.append(fol_obj)

    # Triple sweeping rose-gold & champagne tango ribbons spiraling around the dancers
    ribbon_piv = bpy.data.objects.new("S3_Ribbons_Pivot", None)
    ribbon_piv.location = (0.0, 0.0, z_fl)
    col.objects.link(ribbon_piv)

    bm_rib = bmesh.new()
    for ri, (r0, r1, z0, z1, phase, turns, mi) in enumerate((
        (0.18, 0.44, 0.04, 0.42, 0.0, 1.85, 0),
        (0.46, 0.20, 0.08, 0.36, 2.1, 1.55, 1),
        (0.26, 0.50, 0.12, 0.46, 4.2, 1.40, 0),
    )):
        n_seg = 64
        half_w = 0.026
        prev_u = prev_d = None
        for k in range(n_seg + 1):
            t = k / float(n_seg)
            ang = phase + t * turns * 2.0 * math.pi
            rad = lerp(r0, r1, t) + 0.035 * math.sin(t * math.pi * 3.0)
            z = lerp(z0, z1, t) + 0.02 * math.cos(t * math.pi * 4.0)
            w_t = half_w * math.sin(t * math.pi)
            p_u = bm_rib.verts.new((rad * math.cos(ang), rad * math.sin(ang), z + w_t))
            p_d = bm_rib.verts.new((rad * math.cos(ang), rad * math.sin(ang), z - w_t))
            if prev_u is not None:
                f = bm_rib.faces.new((prev_d, p_d, p_u, prev_u))
                f.material_index = mi
            prev_u, prev_d = p_u, p_d
    ribbons_obj = link_mesh(col, "S3_Tango_Ribbons", bm_rib, [mats["rose_ribbon"], mats["champagne_ribbon"]], smooth=True)
    ribbons_obj.parent = ribbon_piv
    objs.append(ribbons_obj)

    # 12 Floating Crystal Candle Orbs + 28 Rose Petals orbiting gracefully
    orbs_piv = bpy.data.objects.new("S3_Orbs_Pivot", None)
    orbs_piv.location = (0.0, 0.0, z_fl)
    col.objects.link(orbs_piv)
    bm_o = bmesh.new()
    for oi in range(12):
        a = 2.0 * math.pi * oi / 12.0
        r = 0.36 + 0.24 * (oi % 3) / 2.0
        z = 0.16 + 0.34 * ((oi * 5) % 12) / 12.0
        ret = bmesh.ops.create_uvsphere(bm_o, u_segments=12, v_segments=8, radius=0.022)
        bmesh.ops.translate(bm_o, vec=(r * math.cos(a), r * math.sin(a), z), verts=ret["verts"])
        for f in {f for v in ret["verts"] for f in v.link_faces}:
            f.material_index = 0
    for pi in range(28):
        a = 2.0 * math.pi * pi / 28.0 + 0.15
        r = 0.22 + 0.44 * ((pi * 7) % 11) / 11.0
        z = 0.10 + 0.42 * ((pi * 3) % 13) / 13.0
        xf = Matrix.Translation((r * math.cos(a), r * math.sin(a), z)) @ Matrix.Rotation(a, 4, "Z") @ Matrix.Rotation(0.6, 4, "X")
        add_box(bm_o, (0, 0, 0), (0.026, 0.016, 0.004), mi=1, mat_xform=xf)
    orbs_obj = link_mesh(col, "S3_CandleOrbs_Petals", bm_o, [mats["candle_glow"], mats["crimson_gown"]], smooth=True)
    orbs_obj.parent = orbs_piv
    objs.append(orbs_obj)

    return {
        "collection": col,
        "objects": objs,
        "chand_root": chand_root,
        "tier_upper": tier_upper,
        "tier_lower": tier_lower,
        "chand_light": chand_light,
        "couple_root": couple_root,
        "follow_piv": follow_piv,
        "ribbon_piv": ribbon_piv,
        "orbs_piv": orbs_piv,
    }


def _make_camera(col, name: str, loc, tgt, lens: float = 45.0):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.clip_start = 0.05
    cd.clip_end = 100.0
    co = bpy.data.objects.new(name, cd)
    co.location = loc
    co.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    col.objects.link(co)
    return co


def _setup_8_cameras(scene, f_end: int) -> Tuple[Dict[str, object], List[Tuple[int, str, str]]]:
    """Create 8 balanced director's cut cameras bound via ``scene.timeline_markers``."""
    col = make_collection(scene, "Cinema_Cameras_8")
    specs = {
        "Cam_01_Master": ((0.0, -4.95, 1.72), (0.0, 0.05, 0.16), 36.0),
        "Cam_02_Projector_35mm": ((-2.05, -2.15, 0.92), (-0.35, 0.05, 0.14), 52.0),
        "Cam_03_JazzBooth_Orbit": ((-1.65, -2.20, 1.15), (0.05, 0.10, 0.14), 48.0),
        "Cam_04_Tonearm_Dissolve": ((1.85, -2.05, 1.05), (0.05, 0.0, 0.06), 50.0),
        "Cam_05_BegoniaDoor_Macro": ((0.0, -1.72, 0.44), (0.0, 0.08, 0.18), 54.0),
        "Cam_06_Piano_LowAngle": ((0.42, -1.35, 0.34), (-0.02, 0.08, 0.16), 58.0),
        "Cam_07_Chandelier_Sweep": ((0.0, -2.35, 0.94), (0.0, 0.02, 0.30), 42.0),
        "Cam_08_TopCrane_Ballroom": ((0.0, -1.55, 2.25), (0.0, 0.02, 0.12), 40.0),
    }
    cams: Dict[str, object] = {}
    for cname, (loc, tgt, lens) in specs.items():
        cams[cname] = _make_camera(col, cname, loc, tgt, lens=lens)

    def _f(frac: float) -> int:
        return max(1, min(f_end, int(round(1 + frac * (f_end - 1)))))

    cut_schedule = [
        (1, "Cam_01_Master", "Cut_01_Master_Intro"),
        (_f(0.12), "Cam_02_Projector_35mm", "Cut_02_Projector_35mm"),
        (_f(0.20), "Cam_03_JazzBooth_Orbit", "Cut_03_JazzBooth_Orbit"),
        (_f(0.31), "Cam_04_Tonearm_Dissolve", "Cut_04_Tonearm_Dissolve"),
        (_f(0.42), "Cam_05_BegoniaDoor_Macro", "Cut_05_BegoniaDoor_Macro"),
        (_f(0.53), "Cam_06_Piano_LowAngle", "Cut_06_Piano_LowAngle"),
        (_f(0.60), "Cam_01_Master", "Cut_07_Master_Act3Reveal"),
        (_f(0.68), "Cam_07_Chandelier_Sweep", "Cut_08_Chandelier_Sweep"),
        (_f(0.81), "Cam_08_TopCrane_Ballroom", "Cut_09_TopCrane_Ballroom"),
        (_f(0.93), "Cam_01_Master", "Cut_10_Master_Outro"),
    ]
    bind_camera_cuts(scene, cut_schedule)
    return cams, cut_schedule


def _bake_3band_lighting_and_motion(
    scene,
    tt: Dict,
    s1: Dict,
    s2: Dict,
    s3: Dict,
    audio: Dict,
    f_end: int,
    fps: int,
) -> None:
    """Animate hardware, 3-act transformations, 3D field dissolves, and 3-band beat lighting."""
    def _f(frac: float) -> int:
        return max(1, min(f_end, int(round(1 + frac * (f_end - 1)))))

    f_drop = _f(0.035)
    f_s1_in_end = _f(0.12)
    f_t12_0, f_t12_1 = _f(0.35), _f(0.39)
    f_door_0, f_door_1 = _f(0.44), _f(0.56)
    f_t23_0, f_t23_1 = _f(0.59), _f(0.63)
    f_erode_0, f_erode_1 = _f(0.94), _f(0.985)
    f_lift_0 = _f(0.96)

    # 1. Hardware: integer-revolution vinyl spin, dual projector reels, tonearm drop/return loop
    revs = max(2, round((f_end / float(fps)) / 4.0))
    bake_scalar_curve(tt["vinyl_ring"], "rotation_euler", [(1, 0.0), (f_drop, 0.0), (f_lift_0, -revs * 2.0 * math.pi), (f_end, -revs * 2.0 * math.pi)], index=2)
    reel_revs = revs * 2
    bake_scalar_curve(tt["reel_front"], "rotation_euler", [(1, 0.0), (f_drop, 0.0), (f_lift_0, -reel_revs * 2.0 * math.pi), (f_end, -reel_revs * 2.0 * math.pi)], index=1)
    bake_scalar_curve(tt["reel_rear"], "rotation_euler", [(1, 0.0), (f_drop, 0.0), (f_lift_0, -reel_revs * 2.0 * math.pi), (f_end, -reel_revs * 2.0 * math.pi)], index=1)

    bake_scalar_curve(
        tt["arm_yaw"], "rotation_euler",
        [(1, math.radians(-22.0)), (max(2, f_drop - 12), math.radians(-22.0)), (f_drop, math.radians(10.0)), (f_lift_0, math.radians(10.0)), (f_end, math.radians(-22.0))],
        index=2,
    )
    bake_scalar_curve(
        tt["arm_lift"], "rotation_euler",
        [(1, math.radians(8.0)), (max(2, f_drop - 8), math.radians(14.0)), (f_drop, math.radians(-2.5)), (f_lift_0, math.radians(-2.5)), (min(f_end - 1, f_lift_0 + 8), math.radians(14.0)), (f_end, math.radians(8.0))],
        index=0,
    )

    # 2. Native C++ AVERAGE 3D-Noise Field Dissolve controllers + visibility windows
    col_ctrl = make_collection(scene, "Cinema_Dissolve_Ctrls")

    def _make_ctrl(cname: str, keys: List[Tuple[int, float]]):
        ctrl = bpy.data.objects.new(cname, None)
        col_ctrl.objects.link(ctrl)
        bake_scalar_curve(ctrl, "scale", keys, index=0)
        return ctrl

    _make_ctrl("FD_Ctrl_S1", [(1, 0.0), (f_drop, 0.0), (f_s1_in_end, 1.0), (f_t12_0, 1.0), (f_t12_1, 0.0), (f_end, 0.0)])
    _make_ctrl("FD_Ctrl_S2", [(1, 0.0), (f_t12_0, 0.0), (f_t12_1, 1.0), (f_t23_0, 1.0), (f_t23_1, 0.0), (f_end, 0.0)])
    _make_ctrl("FD_Ctrl_S3", [(1, 0.0), (f_t23_0, 0.0), (f_t23_1, 1.0), (f_erode_0, 1.0), (f_erode_1, 0.0), (f_end, 0.0)])

    inject_collection_dissolve(s1["objects"], "FD_Ctrl_S1", mode="GROW", edge_color=(1.0, 0.52, 0.24))
    inject_collection_dissolve(s2["objects"], "FD_Ctrl_S2", mode="REBUILD", edge_color=(1.0, 0.72, 0.22))
    inject_collection_dissolve(s3["objects"], "FD_Ctrl_S3", mode="ERODE", edge_color=(1.0, 0.42, 0.56))

    _set_vis_window(s1["objects"], 1, f_drop, f_t12_1 + 1, f_end)
    _set_vis_window(s2["objects"], 1, f_t12_0, f_t23_1 + 1, f_end)
    _set_vis_window(s3["objects"], 1, f_t23_0, f_erode_1 + 1, f_end)

    # 3. Act 1 Mic acoustic halo expansion
    for hi, ho in enumerate(s1["halos"]):
        sc_keys = []
        for f in range(f_drop, f_t12_1 + 1, 3):
            p = ((f - f_drop) / 28.0 + hi * 0.25) % 1.0
            sc = 0.65 + 0.70 * p
            sc_keys.append((f, (sc, sc, 1.0)))
        bake_transform_curve(ho, sc_keys, data_path="scale")

    # 4. Act 2 Begonia bi-fold doors swing 8 deg -> 78 deg + piano lid opens 16 deg -> 44 deg + double bass sway
    for side, sgn in (("L", -1.0), ("R", 1.0)):
        out_keys, in_keys = [], []
        for f in range(f_t12_0, f_t23_1 + 1, 3):
            u = smoother_step(f, f_door_0, f_door_1)
            ang = math.radians(lerp(8.0, 78.0, u))
            out_keys.append((f, sgn * ang))
            in_keys.append((f, -sgn * ang * 1.45))
        bake_scalar_curve(s2["door_pivots"][f"{side}_out"], "rotation_euler", out_keys, index=2)
        bake_scalar_curve(s2["door_pivots"][f"{side}_in"], "rotation_euler", in_keys, index=2)

    lid_keys = [(f, -math.radians(lerp(16.0, 44.0, smoother_step(f, f_door_0, f_door_1)))) for f in range(f_t12_0, f_t23_1 + 1, 4)]
    bake_scalar_curve(s2["piano_lid"], "rotation_euler", lid_keys, index=1)

    bpm = float(audio["bpm"])
    bass_keys = [
        (f, math.radians(8.0 * math.sin(2.0 * math.pi * (f / float(fps)) * (bpm / 120.0))))
        for f in range(f_t12_0, f_t23_1 + 1, 3)
    ]
    bake_scalar_curve(s2["double_bass"], "rotation_euler", bass_keys, index=1)

    # 5. Act 3 Descending crystal chandelier + counter-rotation + waltzing couple tango dip + ribbons/orbs
    z_fl = STAGE_Z + 0.014
    ch_loc, u_rot, l_rot, c_rot, dip_rot, rib_rot, orb_rot = [], [], [], [], [], [], []
    f_dip_mid = _f(0.74)
    for f in range(f_t23_0, f_erode_1 + 1, 3):
        u_desc = smoother_step(f, f_t23_0, _f(0.70))
        ch_z = z_fl + lerp(0.76, 0.53, u_desc) + 0.014 * math.sin((f - f_t23_0) * 0.07)
        ch_loc.append((f, (0.0, 0.0, ch_z)))
        t_s = (f - f_t23_0) / float(fps)
        u_rot.append((f, t_s * 0.55))
        l_rot.append((f, -t_s * 0.85))
        c_rot.append((f, t_s * 1.15))
        dip = math.exp(-((f - f_dip_mid) / max(8.0, f_end * 0.035)) ** 2)
        dip_rot.append((f, math.radians(24.0 * dip)))
        rib_rot.append((f, -t_s * 0.72))
        orb_rot.append((f, t_s * 0.35))

    bake_transform_curve(s3["chand_root"], ch_loc, data_path="location")
    bake_scalar_curve(s3["tier_upper"], "rotation_euler", u_rot, index=2)
    bake_scalar_curve(s3["tier_lower"], "rotation_euler", l_rot, index=2)
    bake_scalar_curve(s3["couple_root"], "rotation_euler", c_rot, index=2)
    bake_scalar_curve(s3["follow_piv"], "rotation_euler", dip_rot, index=1)
    bake_scalar_curve(s3["ribbon_piv"], "rotation_euler", rib_rot, index=2)
    bake_scalar_curve(s3["orbs_piv"], "rotation_euler", orb_rot, index=2)

    # 6. 3-Band Beat-Reactive Scene Lighting (loop-enveloped; front signbox fill held strictly constant!)
    step = max(2, f_end // 240)
    frames_grid = sorted(set([1, f_end] + list(range(1, f_end + 1, step))))
    bulb_curves: List[List[Tuple[int, float]]] = [[], [], []]
    neon_r_keys, neon_t_keys, beam_keys, key_keys, rim_c_keys, rim_w_keys, chand_l_keys = [], [], [], [], [], [], []
    lantern_keys: List[Tuple[int, float]] = []

    for f in frames_grid:
        env = loop_envelope(f, 1, f_end, max(8, f_end // 24), max(8, f_end // 24))
        low = sample_band(audio, "bass", f, smooth_radius=2)
        mid = sample_band(audio, "vocal", f, smooth_radius=2)
        high = sample_band(audio, "high", f, smooth_radius=1)
        beat_idx = int(((f - 1) / float(fps)) * (bpm / 60.0))

        # Low band: 3-phase marquee bulb chase + dual neon pulse + storm lantern breath
        for pi in range(3):
            chase = 1.0 if (beat_idx % 3 == pi) else 0.35
            bulb_curves[pi].append((f, 3.2 + env * (1.4 + 4.2 * low * chase)))
        neon_r_keys.append((f, 3.6 + env * 2.2 * low))
        neon_t_keys.append((f, 2.8 + env * 1.8 * (0.5 * low + 0.5 * high)))
        lantern_keys.append((f, 14.0 * (1.0 + 0.22 * env * (low - 0.35))))

        # Mid band: subtle Tyndall projector beam + alternating warm/cool cinema rim accents
        beam_keys.append((f, 0.07 + env * 0.09 * mid))
        key_keys.append((f, 145.0 * (1.0 + 0.18 * env * mid)))
        alt = 1.0 if (beat_idx % 2 == 0) else 0.0
        rim_c_keys.append((f, 115.0 * (1.0 + 0.28 * env * mid * alt)))
        rim_w_keys.append((f, 85.0 * (1.0 + 0.34 * env * mid * (1.0 - alt))))

        # High band: Chandelier diamond sparkle
        chand_l_keys.append((f, 36.0 * (1.0 + 0.55 * env * high)))

    for pi, mat_b in enumerate(tt["materials"]["bulbs"]):
        em = mat_b.node_tree.nodes.get("Emission")
        if em:
            bake_scalar_curve(em.inputs["Strength"], "default_value", bulb_curves[pi])
    for mat_n, ks in ((tt["materials"]["neon_red"], neon_r_keys), (tt["materials"]["neon_teal"], neon_t_keys)):
        em = mat_n.node_tree.nodes.get("Emission")
        if em:
            bake_scalar_curve(em.inputs["Strength"], "default_value", ks)
    b_val = tt["materials"]["beam"].node_tree.nodes.get("BeamStrength")
    if b_val:
        bake_scalar_curve(b_val.outputs[0], "default_value", beam_keys)

    bake_scalar_curve(tt["lights"]["key"].data, "energy", key_keys)
    bake_scalar_curve(tt["lights"]["rim_cool"].data, "energy", rim_c_keys)
    bake_scalar_curve(tt["lights"]["rim_warm"].data, "energy", rim_w_keys)
    for lo in tt["lights"]["lanterns"]:
        bake_scalar_curve(lo.data, "energy", lantern_keys)
    bake_scalar_curve(s3["chand_light"].data, "energy", chand_l_keys)


def _render_showcase_grid(scene, cams: Dict[str, object], f_end: int, out_path: Path, samples: int, tile_res: str) -> None:
    """Render 4 representative multi-camera angles and stitch a clean 2x2 showcase image."""
    w_str, h_str = tile_res.lower().split("x")
    tw, th = int(w_str), int(h_str)

    scene.cycles.samples = samples
    scene.render.resolution_x = tw
    scene.render.resolution_y = th
    scene.render.image_settings.file_format = "PNG"

    def _f(frac: float) -> int:
        return max(1, min(f_end, int(round(1 + frac * (f_end - 1)))))

    shots = [
        (1, "Cam_01_Master", "01  Cam_01_Master · Grand Cinema Turntable (Loop Anchor)"),
        (_f(0.55), "Cam_05_BegoniaDoor_Macro", "02  Cam_05_BegoniaDoor · Unfolding Doors & Grand Piano"),
        (_f(0.74), "Cam_07_Chandelier_Sweep", "03  Cam_07_Chandelier · Crystal Waltz & Tango Ribbons"),
        (_f(0.86), "Cam_08_TopCrane_Ballroom", "04  Cam_08_TopCrane · Elevated Ballroom Kaleidoscope"),
    ]

    tmp_dir = out_path.parent / "_tmp_cinema_showcase"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    tile_paths: List[Path] = []
    # Clear timeline markers temporarily during explicit camera showcase stills
    saved_markers = [(m.name, m.frame, m.camera) for m in scene.timeline_markers]
    scene.timeline_markers.clear()
    try:
        for idx, (frame, cam_name, _) in enumerate(shots):
            scene.camera = cams[cam_name]
            scene.frame_set(frame)
            tp = tmp_dir / f"tile_{idx:02d}.png"
            scene.render.filepath = str(tp.resolve())
            bpy.ops.render.render(write_still=True)
            tile_paths.append(tp)
    finally:
        for mname, mf, mcam in saved_markers:
            mk = scene.timeline_markers.new(name=mname, frame=mf)
            mk.camera = mcam

    out_path.parent.mkdir(parents=True, exist_ok=True)
    # Stitch 2x2 using Pillow if available, else pure Blender bpy.data.images
    try:
        from PIL import Image, ImageDraw, ImageFont

        pad = 16
        bar_h = 34
        grid = Image.new("RGB", (tw * 2 + pad * 3, th * 2 + pad * 3 + bar_h * 2), (12, 12, 15))
        draw = ImageDraw.Draw(grid)
        font = ImageFont.load_default()
        for idx, (tp, (_, _, label)) in enumerate(zip(tile_paths, shots)):
            im = Image.open(tp).convert("RGB")
            col_i, row_i = idx % 2, idx // 2
            x = pad + col_i * (tw + pad)
            y = pad + row_i * (th + bar_h + pad)
            grid.paste(im, (x, y))
            draw.rectangle([x, y, x + tw - 1, y + th - 1], outline=(154, 127, 78), width=2)
            draw.text((x + 8, y + th + 9), label, fill=(234, 204, 138), font=font)
        if out_path.suffix.lower() in (".jpg", ".jpeg"):
            grid.save(out_path, quality=92, optimize=True)
        else:
            grid.save(out_path, optimize=True)
    except ImportError:
        import numpy as np

        arrs = []
        for tp in tile_paths:
            img = bpy.data.images.load(str(tp))
            buf = np.empty(tw * th * 4, dtype=np.float32)
            img.pixels.foreach_get(buf)
            bpy.data.images.remove(img)
            arrs.append(buf.reshape((th, tw, 4)))
        pad = 14
        fw, fh = tw * 2 + pad * 3, th * 2 + pad * 3
        canvas = np.zeros((fh, fw, 4), dtype=np.float32)
        canvas[:, :, 0] = 0.018
        canvas[:, :, 1] = 0.018
        canvas[:, :, 2] = 0.022
        canvas[:, :, 3] = 1.0
        # Blender image pixels are bottom-up: row 0 is bottom (tiles 2 & 3), row 1 is top (tiles 0 & 1)
        placements = [
            (arrs[2], pad, pad),
            (arrs[3], pad, pad * 2 + tw),
            (arrs[0], pad * 2 + th, pad),
            (arrs[1], pad * 2 + th, pad * 2 + tw),
        ]
        for tile, y0, x0 in placements:
            canvas[y0 : y0 + th, x0 : x0 + tw, :] = tile
            # Subtle champagne-gold 2px frame around each panel
            gold = np.array([0.48, 0.36, 0.18, 1.0], dtype=np.float32)
            canvas[y0 - 2 : y0, x0 - 2 : x0 + tw + 2, :] = gold
            canvas[y0 + th : y0 + th + 2, x0 - 2 : x0 + tw + 2, :] = gold
            canvas[y0 : y0 + th, x0 - 2 : x0, :] = gold
            canvas[y0 : y0 + th, x0 + tw : x0 + tw + 2, :] = gold
        out_img = bpy.data.images.new("Showcase2x2", width=fw, height=fh, alpha=False)
        out_img.pixels.foreach_set(canvas.ravel())
        out_img.filepath_raw = str(out_path.resolve())
        out_img.file_format = "JPEG" if out_path.suffix.lower() in (".jpg", ".jpeg") else "PNG"
        out_img.save()
        bpy.data.images.remove(out_img)

    for tp in tile_paths:
        tp.unlink(missing_ok=True)
    try:
        tmp_dir.rmdir()
    except OSError:
        pass
    print(f"[cinema_stage_jazz] Saved 2x2 showcase -> {out_path.resolve()}")


def main() -> int:
    args = parse_args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    S = bpy.context.scene
    S.render.fps = args.fps
    S.frame_start = 1
    S.frame_end = max(180, args.frames)

    setup_cinema_cycles(S, samples=args.samples, res_x=1920, res_y=1080)
    setup_fog_glow_compositor(S, threshold=2.1, strength=0.26)

    tt = build_cinema_turntable(S, title=args.title, watermark=args.watermark, include_backdrop=True)

    stage_mats = {
        "ivory": make_pbr_mat("STG_Ivory_Marble", (0.82, 0.78, 0.72), roughness=0.14, coat=0.45),
        "ebony": make_pbr_mat("STG_Ebony_Piano", (0.015, 0.015, 0.018), roughness=0.10, coat=0.85),
        "crimson_tile": make_pbr_mat("STG_Crimson_Tile", (0.34, 0.025, 0.032), roughness=0.18, coat=0.40),
        "velvet": make_pbr_mat("STG_Velvet_Crimson", (0.32, 0.018, 0.024), roughness=0.82),
        "mahogany": make_pbr_mat("STG_Mahogany", (0.14, 0.042, 0.018), roughness=0.26, coat=0.40),
        "brass": make_pbr_mat("STG_Brass", (0.85, 0.65, 0.28), metallic=0.95, roughness=0.20),
        "chrome": make_pbr_mat("STG_Chrome", (0.88, 0.89, 0.92), metallic=0.98, roughness=0.12),
        "crimson_gown": make_pbr_mat("STG_Crimson_Gown", (0.58, 0.04, 0.07), roughness=0.35, coat=0.25),
        "begonia_glass": make_emissive_mat("STG_Begonia_Glass", (1.00, 0.82, 0.56), strength=1.45),
        "candle_glow": make_emissive_mat("STG_Candle_Glow", (1.00, 0.76, 0.36), strength=6.2),
        "gold_glow": make_emissive_mat("STG_Gold_Glow", (1.00, 0.78, 0.34), strength=5.0),
        "rose_glow": make_emissive_mat("STG_Rose_Glow", (1.00, 0.48, 0.52), strength=3.6),
        "crystal": make_emissive_mat("STG_Crystal_Prism", (1.00, 0.94, 0.84), strength=4.8),
        "rose_ribbon": make_emissive_mat("STG_Rose_Ribbon", (1.00, 0.54, 0.58), strength=1.85),
        "champagne_ribbon": make_emissive_mat("STG_Champagne_Ribbon", (1.00, 0.84, 0.60), strength=1.65),
    }

    s1 = _build_stage_s1_cabaret(S, stage_mats)
    s2 = _build_stage_s2_begonia_piano(S, stage_mats)
    s3 = _build_stage_s3_chandelier_waltz(S, stage_mats)
    cams, cuts = _setup_8_cameras(S, S.frame_end)
    audio = load_3band_audio(args.energy, args.beats, n_frames=S.frame_end, fps=args.fps, default_bpm=args.bpm)
    _bake_3band_lighting_and_motion(S, tt, s1, s2, s3, audio, S.frame_end, args.fps)

    S.frame_set(1)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.out.resolve()), compress=True)
    print(f"[cinema_stage_jazz] Saved 8-cam Cinema Edition .blend ({len(cuts)} cuts) -> {args.out.resolve()}")

    if args.render_showcase is not None:
        _render_showcase_grid(S, cams, S.frame_end, args.render_showcase, args.samples, args.tile_res)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
