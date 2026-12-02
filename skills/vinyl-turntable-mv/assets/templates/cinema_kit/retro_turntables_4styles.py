#!/usr/bin/env python3
"""Four 100% procedural 1980s Hong Kong sculptural vinyl turntable archetypes.

Zero external textures, zero external fonts, and zero real-person portraits required:
1. ``tonglau``  — Corner Curved Old Tong Lau tenement with arcade columns, rooftop water tank,
                  fishbone TV antenna, hanging neon signboard, and curved miniature tram track.
2. ``cinema``   — 1980s Grand Cinema parabolic dual-neon marquee arch with 27 bulbs, velvet
                  balustrade, 35mm dual-reel projector, and spotlight gimbal tonearm.
3. ``ferry``    — Streamlined double-ended Victoria Harbour Star Ferry hull with brass portholes,
                  teak plank deck, wheelhouse cabin, wooden bench, and pier streetlamp.
4. ``boombox``  — Asymmetric gunmetal hi-fi boombox tower with chrome woofer, glowing cassette bay,
                  vacuum tubes, cantilevered neon signs, and 36% overhanging vinyl platter.

Usage:
    blender -b --python retro_turntables_4styles.py -- \
        --style tonglau --out ./tonglau_turntable.blend [--render-preview ./preview.png]

    blender -b --python retro_turntables_4styles.py -- \
        --style all --render-showcase ./turntables_4styles_2x2.jpg --samples 48
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path
from typing import Dict, List, Tuple

import bmesh
import bpy
from mathutils import Matrix, Vector

_THIS_DIR = Path(__file__).resolve().parent
if str(_THIS_DIR.parent) not in sys.path:
    sys.path.insert(0, str(_THIS_DIR.parent))

from cinema_kit.cinema_turntable import (  # noqa: E402
    DECK_Z,
    FLOOR_Z,
    Z0,
    _add_text_mesh,
    add_box,
    add_cyl,
    add_prism,
    add_ring,
    add_tube_along_points,
    build_cinema_turntable,
    link_mesh,
    make_anti_washout_signbox_mat,
    make_collection,
    make_emissive_mat,
    make_fresnel_glass_mat,
    make_pbr_mat,
    make_vinyl_groove_mat,
    setup_cinema_cycles,
    setup_fog_glow_compositor,
)


def parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser(description="Build any of 4 procedural retro sculptural turntable styles.")
    ap.add_argument("--style", choices=("tonglau", "cinema", "ferry", "boombox", "all"), default="all")
    ap.add_argument("--out", type=Path, default=None, help="Output .blend path (when --style != all)")
    ap.add_argument("--title", type=str, default="", help="Optional custom backlit signbox title")
    ap.add_argument("--watermark", type=str, default="STUDIO", help="Subtle maker badge text")
    ap.add_argument("--render-preview", type=Path, default=None, help="Optional single-style studio render")
    ap.add_argument("--render-showcase", type=Path, default=None, help="Optional 2x2 all-4-styles showcase JPEG/PNG")
    ap.add_argument("--samples", type=int, default=44)
    ap.add_argument("--tile-res", type=str, default="960x540")
    return ap.parse_args(argv)


def _setup_darkroom_studio(scene, cam_loc=(0.0, -4.45, 2.25), cam_tgt=(0.0, 0.0, 0.05), lens: float = 42.0):
    """Build a 360-degree seamless dark studio sweep + calibrated 3-point AgX lookdev rig."""
    col = make_collection(scene, "Studio_Lookdev")
    m_floor = make_pbr_mat("STD_Dark_Sweep", (0.012, 0.015, 0.020), roughness=0.42, coat=0.18, ao_darken=0.0)
    bm = bmesh.new()
    add_cyl(bm, (0.0, 0.0, FLOOR_Z - 0.05), 14.0, 14.0, 0.10, seg=64, mi=0)
    link_mesh(col, "STD_Floor", bm, [m_floor], smooth=True)

    world = bpy.data.worlds.get("Studio_World") or bpy.data.worlds.new("Studio_World")
    scene.world = world
    world.use_nodes = True
    wnt = world.node_tree
    wnt.nodes.clear()
    wout = wnt.nodes.new("ShaderNodeOutputWorld")
    wbg = wnt.nodes.new("ShaderNodeBackground")
    wbg.inputs["Color"].default_value = (0.008, 0.012, 0.018, 1.0)
    wbg.inputs["Strength"].default_value = 0.45
    wnt.links.new(wbg.outputs["Background"], wout.inputs["Surface"])

    def _area(name: str, loc, tgt, energy: float, color, size: float):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy
        ld.color = color
        ld.size = size
        lo = bpy.data.objects.new(name, ld)
        lo.location = loc
        lo.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        col.objects.link(lo)
        return lo

    _area("STD_Key_Warm", (-2.6, -2.8, 3.0), (0.0, 0.0, 0.1), 175.0, (1.00, 0.88, 0.72), 2.0)
    _area("STD_Rim_Cyan", (3.1, 2.4, 2.3), (0.0, 0.0, 0.12), 145.0, (0.55, 0.82, 1.00), 2.2)
    _area("STD_Fill_Front", (0.2, -3.6, 1.2), (0.0, -0.3, -0.1), 32.0, (0.94, 0.92, 0.88), 1.6)

    cd = bpy.data.cameras.new("STD_Hero_Cam")
    cd.lens = lens
    co = bpy.data.objects.new("STD_Hero_Cam", cd)
    co.location = cam_loc
    co.rotation_euler = (Vector(cam_tgt) - Vector(cam_loc)).to_track_quat("-Z", "Y").to_euler()
    col.objects.link(co)
    scene.camera = co
    return co


def _add_full_vinyl_disc(col, center: Tuple[float, float, float], r_vinyl: float, mats: Dict, name: str = "Vinyl_Full"):
    """Full anisotropic vinyl platter with procedural concentric Art Deco label (zero portraits)."""
    cx, cy, cz = center
    bm = bmesh.new()
    add_cyl(bm, (cx, cy, cz - 0.020), r_vinyl + 0.048, r_vinyl + 0.042, 0.036, seg=96, mi=1)  # Brass platter rim
    add_cyl(bm, (cx, cy, cz - 0.005), r_vinyl, r_vinyl, 0.014, seg=128, mi=0)                  # Anisotropic vinyl
    add_cyl(bm, (cx, cy, cz + 0.003), r_vinyl * 0.34, r_vinyl * 0.34, 0.004, seg=64, mi=2)     # Cream Art Deco label
    add_ring(bm, (cx, cy), r_vinyl * 0.24, r_vinyl * 0.27, cz + 0.004, cz + 0.007, seg=48, mi_top=1, mi_side=1)
    add_cyl(bm, (cx, cy, cz + 0.022), 0.062, 0.048, 0.040, seg=32, mi=1)                       # Brass record weight
    add_cyl(bm, (cx, cy, cz + 0.046), 0.012, 0.010, 0.022, seg=16, mi=3)                       # Chrome spindle
    return link_mesh(col, name, bm, [mats["vinyl"], mats["brass"], mats["label"], mats["chrome"]], smooth=True)


def _add_signbox(col, center, yaw_deg: float, title: str, mats: Dict, name: str = "Backlit_Signbox"):
    """Mount an anti-washout backlit title signbox cleanly outside the chassis."""
    piv = bpy.data.objects.new(name + "_Pivot", None)
    piv.location = center
    piv.rotation_euler = (0.0, 0.0, math.radians(yaw_deg))
    col.objects.link(piv)

    bm = bmesh.new()
    add_box(bm, (0.0, 0.0, 0.0), (0.94, 0.085, 0.28), mi=0, bevel=0.007)
    add_box(bm, (0.0, -0.044, 0.0), (0.87, 0.008, 0.22), mi=1)
    add_box(bm, (0.0, -0.052, 0.0), (0.88, 0.004, 0.228), mi=2)
    mo = link_mesh(col, name + "_Body", bm, [mats["brass"], mats["signbox"], mats["glass"]], smooth=False)
    mo.parent = piv
    txt = _add_text_mesh(col, name + "_Text", title[:22], 0.078, 0.007, mats["ink"], (0.0, -0.049, 0.0), (math.pi * 0.5, 0.0, 0.0))
    txt.parent = piv
    return piv


def _shared_mats() -> Dict:
    return {
        "vinyl": make_vinyl_groove_mat("RT_Vinyl"),
        "brass": make_pbr_mat("RT_Brass", (0.84, 0.64, 0.28), metallic=0.94, roughness=0.22),
        "chrome": make_pbr_mat("RT_Chrome", (0.88, 0.89, 0.92), metallic=0.98, roughness=0.11),
        "label": make_pbr_mat("RT_Label_Ivory", (0.82, 0.74, 0.58), roughness=0.45),
        "signbox": make_anti_washout_signbox_mat("RT_Signbox"),
        "glass": make_fresnel_glass_mat("RT_Glass", 0.08),
        "ink": make_pbr_mat("RT_Ink", (0.06, 0.02, 0.02), roughness=0.42),
        "emerald": make_pbr_mat("RT_Emerald", (0.020, 0.165, 0.120), metallic=0.08, roughness=0.24, coat=0.50),
        "stucco": make_pbr_mat("RT_TongLau_Stucco", (0.64, 0.60, 0.52), roughness=0.68, bump_scale=35.0, bump_strength=0.10),
        "concrete": make_pbr_mat("RT_Concrete", (0.32, 0.31, 0.29), roughness=0.76, bump_scale=28.0, bump_strength=0.08),
        "teak": make_pbr_mat("RT_Teak_Deck", (0.42, 0.25, 0.12), roughness=0.34, coat=0.28, bump_scale=48.0, bump_strength=0.06),
        "cream": make_pbr_mat("RT_Cream_Hull", (0.82, 0.79, 0.72), roughness=0.26, coat=0.42),
        "gunmetal": make_pbr_mat("RT_Gunmetal", (0.065, 0.070, 0.078), metallic=0.84, roughness=0.26, coat=0.35),
        "win_glow": make_emissive_mat("RT_Window_Warm", (1.00, 0.78, 0.42), strength=3.6),
        "neon_red": make_emissive_mat("RT_Neon_Red", (1.00, 0.18, 0.14), strength=5.0),
        "neon_cyan": make_emissive_mat("RT_Neon_Cyan", (0.20, 0.92, 0.94), strength=4.6),
        "neon_gold": make_emissive_mat("RT_Neon_Gold", (1.00, 0.76, 0.30), strength=4.8),
        "crimson": make_pbr_mat("RT_Crimson", (0.42, 0.03, 0.03), roughness=0.26, coat=0.45),
    }


def build_style_tonglau(scene, title: str = "TONG LAU NIGHTS") -> None:
    """Style 1: Corner Curved Old Tong Lau tenement + tram track + rooftop antenna."""
    mats = _shared_mats()
    col = make_collection(scene, "Turntable_TongLau")
    _add_full_vinyl_disc(col, (0.05, -0.05, Z0), 0.96, mats, "TL_Vinyl")

    bm = bmesh.new()
    # Curved base plinth + emerald arcade fascia + sidewalk slab resting cleanly on FLOOR_Z
    add_cyl(bm, (0.0, 0.0, FLOOR_Z + 0.045), 1.56, 1.56, 0.09, seg=64, mi=1)
    add_cyl(bm, (0.0, 0.0, (FLOOR_Z + DECK_Z) * 0.5), 1.38, 1.42, DECK_Z - FLOOR_Z - 0.06, seg=64, mi=0)
    add_ring(bm, (0.0, 0.0), 1.36, 1.44, DECK_Z - 0.16, DECK_Z - 0.02, seg=64, mi_top=2, mi_side=2)
    # 7 Arcade pillars around the front perimeter
    for deg in range(-150, 35, 30):
        a = math.radians(deg)
        add_box(bm, (1.42 * math.cos(a), 1.42 * math.sin(a), (FLOOR_Z + DECK_Z) * 0.5), (0.09, 0.09, DECK_Z - FLOOR_Z - 0.04), mi=2, bevel=0.008)

    # Curved 2-story Tong Lau wing hugging the back-left arc (65 deg .. 205 deg)
    n_arc = 20
    for i in range(n_arc):
        a0 = math.radians(65.0 + 140.0 * i / n_arc)
        a1 = math.radians(65.0 + 140.0 * (i + 1) / n_arc)
        am = 0.5 * (a0 + a1)
        seg_w = 1.24 * (a1 - a0) * 1.12
        xf = Matrix.Translation((1.18 * math.cos(am), 1.18 * math.sin(am), 0.34)) @ Matrix.Rotation(am + math.pi * 0.5, 4, "Z")
        add_box(bm, (0, 0, 0), (seg_w, 0.44, 0.78), mi=0, mat_xform=xf)
        # Rooftop parapet cornice
        xf_p = Matrix.Translation((1.18 * math.cos(am), 1.18 * math.sin(am), 0.77)) @ Matrix.Rotation(am + math.pi * 0.5, 4, "Z")
        add_box(bm, (0, 0, 0), (seg_w * 1.04, 0.48, 0.07), mi=1, mat_xform=xf_p)

    # Warm glowing Tong Lau casement windows facing the vinyl court
    for deg in (92, 128, 166):
        a = math.radians(deg)
        xf = Matrix.Translation((0.95 * math.cos(a), 0.95 * math.sin(a), 0.34)) @ Matrix.Rotation(a + math.pi * 0.5, 4, "Z")
        add_box(bm, (0, 0, 0), (0.24, 0.03, 0.28), mi=4, mat_xform=xf)
        add_box(bm, (0, 0, 0), (0.26, 0.04, 0.025), mi=3, mat_xform=xf)

    # Rooftop penthouse shed + green water tank + fishbone TV antenna
    add_box(bm, (-0.35, 1.08, 0.94), (0.54, 0.38, 0.30), mi=0, bevel=0.01)
    add_box(bm, (-0.35, 0.88, 0.94), (0.26, 0.03, 0.14), mi=4)
    add_cyl(bm, (0.36, 1.12, 0.96), 0.14, 0.14, 0.28, seg=24, mi=2)
    add_cyl(bm, (-0.88, 0.62, 1.06), 0.012, 0.012, 0.56, seg=10, mi=5)
    for z_r in (1.16, 1.24, 1.32):
        add_box(bm, (-0.88, 0.62, z_r), (0.32, 0.012, 0.012), mi=5)

    # Cantilevered glowing vintage crimson signboard off left corner
    add_box(bm, (-1.62, 0.18, 0.44), (0.08, 0.32, 0.38), mi=6, bevel=0.008)
    add_box(bm, (-1.45, 0.18, 0.52), (0.28, 0.02, 0.02), mi=3)
    add_box(bm, (-1.45, 0.18, 0.34), (0.28, 0.02, 0.02), mi=3)

    # Curved front tram rail + tiny double-decker green tram
    for r_tr in (1.06, 1.12):
        pts = [Vector((r_tr * math.cos(math.radians(d)), r_tr * math.sin(math.radians(d)), Z0 + 0.008)) for d in range(-75, 15, 5)]
        add_tube_along_points(bm, pts, 0.007, seg=8, mi=3)
    xf_t = Matrix.Translation((0.76, -0.78, Z0 + 0.10)) @ Matrix.Rotation(math.radians(44.0), 4, "Z")
    add_box(bm, (0, 0, 0), (0.26, 0.11, 0.18), mi=2, bevel=0.010, mat_xform=xf_t)
    add_box(bm, (0, 0, 0), (0.22, 0.116, 0.055), mi=4, mat_xform=xf_t)

    # Glowing neon tonearm on right deck
    add_cyl(bm, (1.12, -0.05, 0.08), 0.09, 0.08, 0.18, seg=20, mi=3)
    add_tube_along_points(bm, [Vector((1.12, -0.05, 0.16)), Vector((0.68, -0.52, 0.06)), Vector((0.46, -0.68, 0.02))], 0.016, seg=12, mi=6)

    link_mesh(
        col, "TL_Architecture", bm,
        [mats["stucco"], mats["concrete"], mats["emerald"], mats["brass"], mats["win_glow"], mats["chrome"], mats["neon_red"]],
        smooth=False,
    )
    _add_signbox(col, (-0.52, -1.32, -0.24), -22.0, title, mats, "TL_Signbox")


def build_style_cinema(scene, title: str = "GRAND CINEMA", watermark: str = "STUDIO") -> None:
    """Style 2: 1980s Grand Cinema Marquee Arch turntable with full vinyl platter."""
    build_cinema_turntable(scene, title=title, watermark=watermark, include_backdrop=False)
    mats = _shared_mats()
    col = bpy.data.collections.get("Cinema_Turntable") or scene.collection
    _add_full_vinyl_disc(col, (0.0, 0.0, Z0), 0.825, mats, "CM_Center_FullVinyl")


def build_style_ferry(scene, title: str = "HARBOUR FERRY") -> None:
    """Style 3: Streamlined Victoria Harbour Star Ferry double-ended hull turntable."""
    mats = _shared_mats()
    col = make_collection(scene, "Turntable_Ferry")
    _add_full_vinyl_disc(col, (0.04, 0.02, Z0), 0.86, mats, "SF_Vinyl")

    bm = bmesh.new()
    # Streamlined oval emerald + cream boat hull resting on illuminated ripple base
    for z0, z1, sx, sy, mi in (
        (FLOOR_Z, FLOOR_Z + 0.05, 2.02, 1.30, 0),
        (FLOOR_Z + 0.05, -0.22, 1.88, 1.18, 0),
        (-0.22, DECK_Z - 0.02, 1.92, 1.22, 1),
        (DECK_Z - 0.02, DECK_Z + 0.025, 1.90, 1.20, 2),
    ):
        pts = [(sx * math.cos(2 * math.pi * i / 56), sy * math.sin(2 * math.pi * i / 56)) for i in range(56)]
        add_prism(bm, pts, z0, z1, mi_side=mi, mi_top=mi, mi_bot=mi)

    # Glowing cyan waterline LED halo around hull base
    wl_pts = [Vector((1.95 * math.cos(2 * math.pi * i / 64), 1.24 * math.sin(2 * math.pi * i / 64), FLOOR_Z + 0.06)) for i in range(65)]
    add_tube_along_points(bm, wl_pts, 0.014, seg=10, mi=6, cap=False)

    # Brass portholes along front hull band
    for deg in (-145, -120, -60, -35):
        a = math.radians(deg)
        px, py = 1.91 * math.cos(a), 1.21 * math.sin(a)
        add_cyl(bm, (px, py, -0.32), 0.058, 0.058, 0.05, seg=18, mi=3, axis="Y")
        add_cyl(bm, (px, py - 0.01, -0.32), 0.040, 0.040, 0.055, seg=16, mi=4, axis="Y")

    # Brass perimeter deck handrail + stanchions
    rail_pts = [Vector((1.82 * math.cos(2 * math.pi * i / 56), 1.13 * math.sin(2 * math.pi * i / 56), DECK_Z + 0.16)) for i in range(57)]
    add_tube_along_points(bm, rail_pts, 0.014, seg=10, mi=3, cap=False)
    for i in range(0, 56, 4):
        a = 2 * math.pi * i / 56
        add_cyl(bm, (1.82 * math.cos(a), 1.13 * math.sin(a), DECK_Z + 0.09), 0.010, 0.010, 0.14, seg=10, mi=3)

    # Left classic Star Ferry wheelhouse cabin + mast + green slatted wooden bench
    add_box(bm, (-1.28, 0.04, 0.14), (0.48, 0.56, 0.34), mi=1, bevel=0.012)
    add_box(bm, (-1.28, 0.04, 0.33), (0.56, 0.64, 0.045), mi=0, bevel=0.008)
    add_box(bm, (-1.03, 0.04, 0.17), (0.03, 0.38, 0.14), mi=4)
    add_cyl(bm, (-1.28, 0.04, 0.56), 0.018, 0.012, 0.44, seg=14, mi=1)
    add_cyl(bm, (-1.28, 0.04, 0.78), 0.028, 0.028, 0.035, seg=12, mi=4)
    # Wooden harbour bench
    add_box(bm, (-0.98, -0.58, 0.04), (0.34, 0.12, 0.03), mi=2)
    add_box(bm, (-0.98, -0.63, 0.11), (0.34, 0.025, 0.12), mi=0)

    # Right nostalgic harbour pier streetlamp + curved brass tonearm
    add_cyl(bm, (1.22, 0.48, 0.28), 0.022, 0.015, 0.62, seg=14, mi=0)
    add_tube_along_points(bm, [Vector((1.22, 0.48, 0.58)), Vector((1.10, 0.40, 0.68)), Vector((0.98, 0.34, 0.60))], 0.014, seg=10, mi=0)
    add_cyl(bm, (0.98, 0.34, 0.55), 0.042, 0.068, 0.08, seg=16, mi=4)
    # Brass bollard tonearm
    add_cyl(bm, (1.22, -0.22, 0.06), 0.075, 0.062, 0.16, seg=20, mi=3)
    add_tube_along_points(bm, [Vector((1.22, -0.22, 0.14)), Vector((0.86, -0.45, 0.08)), Vector((0.55, -0.52, 0.02))], 0.014, seg=12, mi=3)

    link_mesh(
        col, "SF_Hull_Deck", bm,
        [mats["emerald"], mats["cream"], mats["teak"], mats["brass"], mats["win_glow"], mats["chrome"], mats["neon_cyan"]],
        smooth=True,
    )
    _add_signbox(col, (0.0, -1.24, -0.24), 0.0, title, mats, "SF_Signbox")


def build_style_boombox(scene, title: str = "NEON BOOMBOX") -> None:
    """Style 4: Asymmetric retro hi-fi boombox stack + overhanging platter & neon signs."""
    mats = _shared_mats()
    col = make_collection(scene, "Turntable_Boombox")
    # Overhanging right vinyl platter (36% cantilevered)
    _add_full_vinyl_disc(col, (0.76, -0.02, -0.08), 0.72, mats, "BB_Vinyl")

    bm = bmesh.new()
    # Asymmetric stepped gunmetal chassis + glowing crimson underglow strip
    add_box(bm, (-0.42, 0.0, 0.10), (1.16, 0.94, 1.18), mi=0, bevel=0.055)
    add_box(bm, (0.58, 0.0, -0.32), (1.26, 0.88, 0.34), mi=0, bevel=0.032)
    add_box(bm, (0.04, 0.0, FLOOR_Z + 0.025), (2.22, 0.96, 0.04), mi=4, bevel=0.01)

    # Giant chrome-ringed front woofer on lower left tower
    add_ring(bm, (0.0, 0.0), 0.22, 0.30, -0.02, 0.04, seg=48, mi_top=1, mi_side=1)
    # Place woofer assembly rotated onto front face (-Y)
    bm_wf = bmesh.new()
    add_ring(bm_wf, (0.0, 0.0), 0.24, 0.31, 0.0, 0.06, seg=48, mi_top=1, mi_side=1)
    add_cyl(bm_wf, (0.0, 0.0, 0.02), 0.23, 0.14, 0.05, seg=36, mi=0)
    add_cyl(bm_wf, (0.0, 0.0, 0.05), 0.085, 0.085, 0.03, seg=24, mi=1)
    bmesh.ops.rotate(bm_wf, matrix=Matrix.Rotation(math.pi * 0.5, 3, "X"), verts=bm_wf.verts)
    bmesh.ops.translate(bm_wf, vec=(-0.42, -0.49, -0.18), verts=bm_wf.verts)
    link_mesh(col, "BB_Woofer", bm_wf, [mats["gunmetal"], mats["chrome"]], smooth=True)

    # Illuminated cassette deck window + warm amber analog tuner dial
    add_box(bm, (-0.42, -0.475, 0.34), (0.62, 0.03, 0.22), mi=2, bevel=0.008)
    add_cyl(bm, (-0.56, -0.492, 0.34), 0.052, 0.052, 0.02, seg=18, mi=1, axis="Y")
    add_cyl(bm, (-0.28, -0.492, 0.34), 0.052, 0.052, 0.02, seg=18, mi=1, axis="Y")
    add_box(bm, (-0.42, -0.475, 0.16), (0.66, 0.025, 0.095), mi=6)

    # 3 Glowing vacuum tubes on top of the hi-fi stack
    for tx in (-0.66, -0.42, -0.18):
        add_cyl(bm, (tx, 0.02, 0.72), 0.065, 0.065, 0.05, seg=20, mi=2)
        add_cyl(bm, (tx, 0.02, 0.85), 0.044, 0.038, 0.22, seg=20, mi=6)

    # Cantilevered Mong Kok neon signs above tower: circular bullseye + crimson blade + cyan arrow
    ring_pts = [Vector((-0.82 + 0.19 * math.cos(2 * math.pi * i / 36), 0.22, 1.08 + 0.19 * math.sin(2 * math.pi * i / 36))) for i in range(37)]
    add_tube_along_points(bm, ring_pts, 0.016, seg=10, mi=4, cap=False)
    ring_in = [Vector((-0.82 + 0.09 * math.cos(2 * math.pi * i / 28), 0.22, 1.08 + 0.09 * math.sin(2 * math.pi * i / 28))) for i in range(29)]
    add_tube_along_points(bm, ring_in, 0.014, seg=10, mi=5, cap=False)

    # Vertical crimson neon blade + cyan zigzag arrow sign
    add_box(bm, (-0.34, 0.24, 1.12), (0.20, 0.035, 0.44), mi=0)
    add_tube_along_points(bm, [Vector((-0.44, 0.21, 0.90)), Vector((-0.24, 0.21, 0.90)), Vector((-0.24, 0.21, 1.34)), Vector((-0.44, 0.21, 1.34)), Vector((-0.44, 0.21, 0.90))], 0.012, seg=8, mi=4)
    add_box(bm, (0.24, 0.24, 1.02), (0.64, 0.035, 0.26), mi=0)
    zz_pts = [Vector((-0.02 + 0.08 * i, 0.21, 1.02 + (0.06 if i % 2 == 0 else -0.06))) for i in range(7)]
    add_tube_along_points(bm, zz_pts, 0.012, seg=8, mi=5)

    # Right crimson-lit cantilevered tonearm
    add_cyl(bm, (1.36, 0.22, -0.06), 0.075, 0.065, 0.16, seg=20, mi=1)
    add_tube_along_points(bm, [Vector((1.36, 0.22, 0.02)), Vector((1.24, -0.22, -0.02)), Vector((1.06, -0.44, -0.06))], 0.015, seg=12, mi=4)

    link_mesh(
        col, "BB_Stack", bm,
        [mats["gunmetal"], mats["chrome"], mats["brass"], mats["crimson"], mats["neon_red"], mats["neon_cyan"], mats["neon_gold"]],
        smooth=True,
    )
    _add_signbox(col, (0.68, -0.48, -0.32), 0.0, title, mats, "BB_Signbox")


STYLE_BUILDERS = {
    "tonglau": (build_style_tonglau, "TONG LAU NIGHTS", (-2.95, -4.10, 2.15), (-0.05, 0.02, 0.08)),
    "cinema": (build_style_cinema, "GRAND CINEMA", (0.0, -5.05, 2.05), (0.0, 0.0, 0.08)),
    "ferry": (build_style_ferry, "HARBOUR FERRY", (-1.70, -4.55, 2.05), (0.0, 0.0, 0.04)),
    "boombox": (build_style_boombox, "NEON BOOMBOX", (-1.25, -4.75, 1.90), (0.08, 0.0, 0.24)),
}


def _stitch_2x2_numpy(tile_paths: List[Path], tw: int, th: int, out_path: Path) -> None:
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
    canvas[:, :, 0:3] = (0.018, 0.018, 0.022)
    canvas[:, :, 3] = 1.0
    gold = np.array([0.48, 0.36, 0.18, 1.0], dtype=np.float32)

    for tile, y0, x0 in (
        (arrs[2], pad, pad),
        (arrs[3], pad, pad * 2 + tw),
        (arrs[0], pad * 2 + th, pad),
        (arrs[1], pad * 2 + th, pad * 2 + tw),
    ):
        canvas[y0 : y0 + th, x0 : x0 + tw, :] = tile
        canvas[y0 - 2 : y0, x0 - 2 : x0 + tw + 2, :] = gold
        canvas[y0 + th : y0 + th + 2, x0 - 2 : x0 + tw + 2, :] = gold
        canvas[y0 : y0 + th, x0 - 2 : x0, :] = gold
        canvas[y0 : y0 + th, x0 + tw : x0 + tw + 2, :] = gold

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_img = bpy.data.images.new("Turntables4Styles", width=fw, height=fh, alpha=False)
    out_img.pixels.foreach_set(canvas.ravel())
    out_img.filepath_raw = str(out_path.resolve())
    out_img.file_format = "JPEG" if out_path.suffix.lower() in (".jpg", ".jpeg") else "PNG"
    out_img.save()
    bpy.data.images.remove(out_img)


def main() -> int:
    args = parse_args()
    w_str, h_str = args.tile_res.lower().split("x")
    tw, th = int(w_str), int(h_str)

    if args.style != "all":
        builder, default_title, cam_loc, cam_tgt = STYLE_BUILDERS[args.style]
        bpy.ops.wm.read_factory_settings(use_empty=True)
        S = bpy.context.scene
        setup_cinema_cycles(S, samples=args.samples, res_x=tw, res_y=th)
        setup_fog_glow_compositor(S, threshold=2.1, strength=0.24)
        _setup_darkroom_studio(S, cam_loc=cam_loc, cam_tgt=cam_tgt, lens=35.0)
        if args.style == "cinema":
            builder(S, title=args.title or default_title, watermark=args.watermark)
        else:
            builder(S, title=args.title or default_title)
        if args.out is not None:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            bpy.ops.wm.save_as_mainfile(filepath=str(args.out.resolve()), compress=True)
            print(f"[retro_turntables] Saved {args.style} -> {args.out.resolve()}")
        if args.render_preview is not None:
            S.render.image_settings.file_format = "PNG"
            args.render_preview.parent.mkdir(parents=True, exist_ok=True)
            S.render.filepath = str(args.render_preview.resolve())
            bpy.ops.render.render(write_still=True)
        return 0

    # Render all 4 styles into a crisp 2x2 procedural showcase
    out_path = args.render_showcase or Path("./turntables_4styles_2x2.jpg")
    tmp_dir = out_path.parent / "_tmp_4styles"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    tiles: List[Path] = []
    for idx, key in enumerate(("tonglau", "cinema", "ferry", "boombox")):
        builder, default_title, cam_loc, cam_tgt = STYLE_BUILDERS[key]
        bpy.ops.wm.read_factory_settings(use_empty=True)
        S = bpy.context.scene
        setup_cinema_cycles(S, samples=args.samples, res_x=tw, res_y=th)
        setup_fog_glow_compositor(S, threshold=2.1, strength=0.24)
        _setup_darkroom_studio(S, cam_loc=cam_loc, cam_tgt=cam_tgt, lens=35.0)
        if key == "cinema":
            builder(S, title=default_title, watermark=args.watermark)
        else:
            builder(S, title=default_title)
        tp = tmp_dir / f"style_{idx:02d}_{key}.png"
        S.render.image_settings.file_format = "PNG"
        S.render.filepath = str(tp.resolve())
        bpy.ops.render.render(write_still=True)
        tiles.append(tp)

    _stitch_2x2_numpy(tiles, tw, th, out_path)
    for tp in tiles:
        tp.unlink(missing_ok=True)
    try:
        tmp_dir.rmdir()
    except OSError:
        pass
    print(f"[retro_turntables] Saved 4-style 2x2 showcase -> {out_path.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
