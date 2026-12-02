#!/usr/bin/env python3
"""Four 100% procedural 16:9 Cinema Exterior Worlds & Matching Miniature Vinyl Stages.

Zero external textures, zero external fonts, and zero real-person portraits required.
All four worlds share the locked 1980s Grand Cinema turntable (``cinema_turntable.py``)
and pair each exterior environment with a matching miniature diorama inside ``r <= 0.805``:
1. ``rainy_alley`` — Crimson VIP cinema drapes, rain-bokeh arched window, green banker's lamp,
                     amber whiskey glass, and miniature ``1992`` neon reunion alley stage.
2. ``darkroom``    — Silver-halide nocturnal darkroom bench, full-moon window, hanging 35mm film
                     strips, red developing trays, canisters, and mechanical camera-iris orb stage.
3. ``harbour``     — Emerald mosaic balcony, Venetian-blinded bay windows overlooking nocturnal
                     harbour skyline, brass storm lantern, porcelain tea set, and miniature ferry
                     with bursting golden fireworks under the marquee arch.
4. ``jazz``        — Mahogany wood-paneled jazz salon with glowing emerald grid screens, velvet
                     runner, standing vintage chrome microphone, pleated lamp, checkerboard floor,
                     descending 2-tier crystal chandelier, waltzing couple & rose-gold ribbons.

Usage:
    blender -b --python cinema_worlds_4scenes.py -- \
        --world harbour --out ./world_harbour.blend [--render-preview ./harbour.png]

    blender -b --python cinema_worlds_4scenes.py -- \
        --world all --render-showcase ./worlds_4scenes_2x2.jpg --samples 44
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
    FLOOR_Z,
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
    ap = argparse.ArgumentParser(description="Build any of 4 procedural 16:9 Cinema Exterior Worlds + vinyl stages.")
    ap.add_argument("--world", choices=("rainy_alley", "darkroom", "harbour", "jazz", "all"), default="all")
    ap.add_argument("--out", type=Path, default=None, help="Output .blend path (when --world != all)")
    ap.add_argument("--title", type=str, default="", help="Optional backlit signbox title")
    ap.add_argument("--watermark", type=str, default="STUDIO", help="Subtle maker nameplate text")
    ap.add_argument("--render-preview", type=Path, default=None, help="Optional single-world render PNG")
    ap.add_argument("--render-showcase", type=Path, default=None, help="Optional 2x2 all-4-worlds showcase JPEG/PNG")
    ap.add_argument("--samples", type=int, default=44)
    ap.add_argument("--tile-res", type=str, default="960x540")
    return ap.parse_args(argv)


def _setup_hero_camera(scene, loc=(0.0, -4.98, 1.74), tgt=(0.0, 0.06, 0.16), lens: float = 35.5):
    col = make_collection(scene, "World_Camera")
    cd = bpy.data.cameras.new("Cam_World_Master")
    cd.lens = lens
    co = bpy.data.objects.new("Cam_World_Master", cd)
    co.location = loc
    co.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    col.objects.link(co)
    scene.camera = co
    return co


def _add_point_light(col, name: str, loc, energy: float, color, radius: float = 0.10):
    ld = bpy.data.lights.new(name, type="POINT")
    ld.energy = energy
    ld.color = color
    ld.shadow_soft_size = radius
    lo = bpy.data.objects.new(name, ld)
    lo.location = loc
    col.objects.link(lo)
    return lo


def _add_procedural_record_stand(bm, loc: Tuple[float, float, float], mi_frame: int, mi_sleeve: int, mi_gold: int) -> None:
    """Clean portrait-free Art Deco vinyl sleeve & geometric brass stand for table dressing."""
    lx, ly, lz = loc
    xf = Matrix.Translation((lx, ly, lz + 0.34)) @ Matrix.Rotation(math.radians(16.0), 4, "Z") @ Matrix.Rotation(math.radians(-10.0), 4, "X")
    add_box(bm, (0, 0, 0), (0.52, 0.035, 0.56), mi=mi_frame, bevel=0.008, mat_xform=xf)
    add_box(bm, (0, -0.020, 0), (0.44, 0.008, 0.48), mi=mi_sleeve, mat_xform=xf)
    # Geometric Art Deco concentric golden ring emblem (zero portraits!)
    for r in (0.14, 0.075):
        pts = [xf @ Vector((r * math.cos(2 * math.pi * k / 28), -0.026, r * math.sin(2 * math.pi * k / 28))) for k in range(29)]
        add_tube_along_points(bm, pts, 0.007, seg=8, mi=mi_gold, cap=False)


# ====================================================================== World A: Rainy Alley VIP Box

def build_world_rainy_alley(scene, title: str = "RAINY ALLEY 1992", watermark: str = "STUDIO") -> None:
    build_cinema_turntable(scene, title=title, watermark=watermark, include_backdrop=False)
    col = make_collection(scene, "World_A_RainyAlley")
    z_fl = STAGE_Z + 0.012

    m_mahog = make_pbr_mat("WA_Mahogany", (0.045, 0.015, 0.010), roughness=0.22, coat=0.55)
    m_drape = make_pbr_mat("WA_Velvet_Drape", (0.30, 0.015, 0.020), roughness=0.84)
    m_banker = make_emissive_mat("WA_Banker_Emerald", (0.16, 0.92, 0.58), strength=3.2)
    m_brass = make_pbr_mat("WA_Brass", (0.85, 0.64, 0.28), metallic=0.94, roughness=0.22)
    m_amber = make_emissive_mat("WA_Amber_Glow", (1.00, 0.66, 0.26), strength=5.2)
    m_bokeh_r = make_emissive_mat("WA_Bokeh_Crimson", (1.00, 0.24, 0.22), strength=2.8)
    m_bokeh_c = make_emissive_mat("WA_Bokeh_Cyan", (0.24, 0.82, 0.88), strength=2.6)
    m_stone = make_pbr_mat("WA_Wet_Stone", (0.032, 0.038, 0.046), roughness=0.14, coat=0.65)
    m_ivory = make_pbr_mat("WA_Silhouette", (0.90, 0.88, 0.84), roughness=0.35)
    m_sleeve = make_pbr_mat("WA_Sleeve_Emerald", (0.02, 0.14, 0.11), roughness=0.35)

    bm = bmesh.new()
    # Dark mahogany tabletop
    add_box(bm, (0.0, 0.0, FLOOR_Z - 0.04), (10.0, 6.4, 0.08), mi=0)
    # Rear crimson velvet VIP cinema drapes flanking an arched bokeh rain window
    for sx in (-1.0, 1.0):
        for ci in range(6):
            add_cyl(bm, (sx * (1.75 + ci * 0.24), 2.35, 1.1), 0.15, 0.17, 3.8, seg=14, mi=1)
    # Rain-window mullions + floating nocturnal bokeh orbs outside
    add_box(bm, (0.0, 2.75, 1.15), (3.6, 0.06, 0.06), mi=0)
    add_box(bm, (0.0, 2.75, 1.15), (0.06, 0.06, 2.8), mi=0)
    for bx, bz, br, mi_b in (
        (-1.15, 1.55, 0.22, 6), (-0.45, 1.75, 0.18, 4), (0.48, 1.62, 0.24, 5),
        (1.18, 1.48, 0.19, 4), (-0.82, 0.92, 0.15, 5), (0.85, 0.95, 0.16, 6),
    ):
        ret = bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=br)
        bmesh.ops.translate(bm, vec=(bx, 3.8, bz), verts=ret["verts"])
        for f in {f for v in ret["verts"] for f in v.link_faces}:
            f.material_index = mi_b

    # Left green banker's desk lamp + geometric Art Deco sleeve stand (portrait-free!)
    add_cyl(bm, (-2.15, -0.20, FLOOR_Z + 0.03), 0.16, 0.14, 0.06, seg=24, mi=3)
    add_cyl(bm, (-2.15, -0.20, FLOOR_Z + 0.34), 0.022, 0.022, 0.58, seg=12, mi=3)
    add_box(bm, (-2.15, -0.20, FLOOR_Z + 0.64), (0.38, 0.20, 0.13), mi=2, bevel=0.02)
    _add_procedural_record_stand(bm, (-2.02, -0.82, FLOOR_Z), mi_frame=3, mi_sleeve=9, mi_gold=3)

    # Right amber cylinder lamp + whiskey glass
    add_cyl(bm, (2.15, -0.15, FLOOR_Z + 0.24), 0.11, 0.11, 0.42, seg=24, mi=4)
    add_cyl(bm, (2.15, -0.15, FLOOR_Z + 0.03), 0.13, 0.13, 0.06, seg=24, mi=3)
    add_cyl(bm, (1.88, -0.85, FLOOR_Z + 0.12), 0.12, 0.14, 0.22, seg=24, mi=4)

    # Miniature Vinyl Stage: Wet Rainy Alley + 1992 Crimson Neon Gate + Duet Silhouettes
    add_cyl(bm, (0.0, 0.0, z_fl - 0.004), STAGE_R - 0.01, STAGE_R - 0.01, 0.012, seg=64, mi=7)
    for si in range(5):
        add_box(bm, (0.0, -0.24 + si * 0.11, z_fl + 0.012 * (si + 1)), (0.72 - si * 0.05, 0.10, 0.024), mi=7)
    # Neon rooftop portal arch at rear of stage
    for sx in (-0.34, 0.34):
        add_box(bm, (sx, 0.28, z_fl + 0.24), (0.055, 0.055, 0.44), mi=3)
    add_box(bm, (0.0, 0.28, z_fl + 0.44), (0.76, 0.065, 0.11), mi=5, bevel=0.008)
    # Miniature duet silhouettes gazing across the rain-slick steps
    for sx in (-0.08, 0.08):
        add_cyl(bm, (sx, 0.05, z_fl + 0.13), 0.028, 0.022, 0.18, seg=16, mi=8)
        ret_h = bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=0.022)
        bmesh.ops.translate(bm, vec=(sx, 0.05, z_fl + 0.245), verts=ret_h["verts"])
        for f in {f for v in ret_h["verts"] for f in v.link_faces}:
            f.material_index = 8

    link_mesh(
        col, "WA_World_And_Stage", bm,
        [m_mahog, m_drape, m_banker, m_brass, m_amber, m_bokeh_r, m_bokeh_c, m_stone, m_ivory, m_sleeve],
        smooth=True,
    )
    _add_point_light(col, "WA_Stage_Warm", (0.0, 0.08, 0.48), 26.0, (1.0, 0.56, 0.38))
    _add_point_light(col, "WA_Banker_Light", (-2.10, -0.35, FLOOR_Z + 0.52), 18.0, (0.32, 1.0, 0.68))
    _add_point_light(col, "WA_Lamp_R", (2.15, -0.25, FLOOR_Z + 0.32), 20.0, (1.0, 0.68, 0.32))


# ====================================================================== World B: Silver-Halide Film Darkroom

def build_world_darkroom(scene, title: str = "SILVER DARKROOM", watermark: str = "STUDIO") -> None:
    build_cinema_turntable(scene, title=title, watermark=watermark, include_backdrop=False)
    col = make_collection(scene, "World_B_Darkroom")
    z_fl = STAGE_Z + 0.012

    m_bench = make_pbr_mat("WB_Slate_Bench", (0.018, 0.022, 0.028), roughness=0.34, coat=0.25)
    m_wall = make_pbr_mat("WB_Dark_Wall", (0.014, 0.018, 0.026), roughness=0.72)
    m_moon = make_emissive_mat("WB_Full_Moon", (0.94, 0.96, 1.00), strength=4.2)
    m_crimson = make_pbr_mat("WB_Tray_Crimson", (0.36, 0.02, 0.025), roughness=0.24, coat=0.50)
    m_brass = make_pbr_mat("WB_Brass", (0.86, 0.66, 0.30), metallic=0.94, roughness=0.20)
    m_chrome = make_pbr_mat("WB_Chrome", (0.84, 0.86, 0.90), metallic=0.96, roughness=0.14)
    m_orb = make_emissive_mat("WB_Amber_Orb", (1.00, 0.68, 0.34), strength=5.6)
    m_film = make_emissive_mat("WB_Film_Ribbon", (1.00, 0.78, 0.56), strength=2.2)

    bm = bmesh.new()
    add_box(bm, (0.0, 0.0, FLOOR_Z - 0.04), (10.0, 6.4, 0.08), mi=0)
    # Darkroom rear wall framing a large moonlight window
    add_box(bm, (-3.1, 2.5, 1.2), (2.4, 0.25, 3.8), mi=1)
    add_box(bm, (3.1, 2.5, 1.2), (2.4, 0.25, 3.8), mi=1)
    add_box(bm, (0.0, 2.5, 2.65), (4.2, 0.25, 0.9), mi=1)
    # Luminous full moon disk outside window
    add_cyl(bm, (1.32, 4.4, 1.48), 0.34, 0.34, 0.04, seg=36, mi=2, axis="Y")

    # Left darkroom props: red developing tray, safelight bottles & hanging 35mm contact film strips (no portraits!)
    add_box(bm, (-2.15, -0.55, FLOOR_Z + 0.05), (0.62, 0.44, 0.09), mi=3, bevel=0.01)
    for bx in (-2.42, -2.24):
        add_cyl(bm, (bx, 0.08, FLOOR_Z + 0.14), 0.055, 0.055, 0.26, seg=18, mi=3)
    # Clothesline + 3 geometric 35mm film strips hanging on left
    add_tube_along_points(bm, [Vector((-2.65, 1.15, 1.42)), Vector((-1.45, 1.15, 1.38))], 0.008, seg=8, mi=5)
    for fx in (-2.38, -2.02, -1.68):
        add_box(bm, (fx, 1.15, 0.96), (0.14, 0.010, 0.78), mi=5)
        for fi in range(4):
            add_box(bm, (fx, 1.14, 0.68 + fi * 0.18), (0.09, 0.012, 0.11), mi=7)

    # Right darkroom props: stacked silver 35mm film canisters + enlarger post
    add_cyl(bm, (2.05, -0.25, FLOOR_Z + 0.08), 0.24, 0.24, 0.12, seg=32, mi=5)
    add_cyl(bm, (2.15, -0.18, FLOOR_Z + 0.20), 0.22, 0.22, 0.10, seg=32, mi=5)
    add_cyl(bm, (2.38, 0.55, FLOOR_Z + 0.62), 0.035, 0.035, 1.24, seg=14, mi=5)
    add_box(bm, (2.22, 0.48, FLOOR_Z + 1.05), (0.28, 0.22, 0.34), mi=0, bevel=0.015)

    # Miniature Vinyl Stage: Mechanical Brass Camera-Iris Aperture + Glowing Orb + Spiral Film Ribbons
    add_ring(bm, (0.0, 0.0), 0.34, 0.74, z_fl, z_fl + 0.045, seg=64, mi_top=4, mi_side=4)
    for k in range(10):
        a = 2.0 * math.pi * k / 10.0
        xf = Matrix.Translation((0.46 * math.cos(a), 0.46 * math.sin(a), z_fl + 0.052)) @ Matrix.Rotation(a + 0.55, 4, "Z")
        add_box(bm, (0, 0, 0), (0.36, 0.12, 0.014), mi=5, bevel=0.003, mat_xform=xf)
    ret_o = bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=16, radius=0.24)
    bmesh.ops.translate(bm, vec=(0.0, 0.0, z_fl + 0.30), verts=ret_o["verts"])
    for f in {f for v in ret_o["verts"] for f in v.link_faces}:
        f.material_index = 6

    # Spiral 35mm translucent film ribbons orbiting the iris orb
    for phase, r_base in ((0.0, 0.46), (math.pi, 0.54)):
        prev_u = prev_d = None
        for i in range(49):
            t = i / 48.0
            ang = phase + t * 1.65 * 2.0 * math.pi
            z = z_fl + 0.08 + t * 0.46
            rad = r_base - 0.12 * abs(t - 0.5)
            pu = bm.verts.new((rad * math.cos(ang), rad * math.sin(ang), z + 0.042))
            pd = bm.verts.new((rad * math.cos(ang), rad * math.sin(ang), z - 0.042))
            if prev_u is not None:
                f = bm.faces.new((prev_d, pd, pu, prev_u))
                f.material_index = 7
            prev_u, prev_d = pu, pd

    link_mesh(col, "WB_World_And_Stage", bm, [m_bench, m_wall, m_moon, m_crimson, m_brass, m_chrome, m_orb, m_film], smooth=True)
    _add_point_light(col, "WB_Orb_Light", (0.0, 0.0, 0.36), 36.0, (1.0, 0.72, 0.42))
    _add_point_light(col, "WB_Moon_Rim", (1.4, 3.2, 1.8), 65.0, (0.62, 0.80, 1.0))


# ====================================================================== World C: Victoria Harbour Pier & Fireworks

def build_world_harbour(scene, title: str = "HARBOUR FIREWORKS", watermark: str = "STUDIO") -> None:
    build_cinema_turntable(scene, title=title, watermark=watermark, include_backdrop=True)
    col = make_collection(scene, "World_C_HarbourStage")
    z_fl = STAGE_Z + 0.012

    m_water = make_pbr_mat("WC_Harbour_Water", (0.012, 0.048, 0.072), roughness=0.08, coat=0.80)
    m_tower = make_pbr_mat("WC_Tower_Slate", (0.055, 0.068, 0.085), metallic=0.35, roughness=0.30)
    m_emerald = make_pbr_mat("WC_Ferry_Emerald", (0.02, 0.22, 0.15), roughness=0.25, coat=0.45)
    m_cream = make_pbr_mat("WC_Ferry_Cream", (0.86, 0.84, 0.78), roughness=0.30)
    m_brass = make_pbr_mat("WC_Brass", (0.85, 0.65, 0.28), metallic=0.94, roughness=0.22)
    m_fire = make_emissive_mat("WC_Firework_Gold", (1.00, 0.80, 0.36), strength=6.8)
    m_win = make_emissive_mat("WC_Tower_Glow", (1.00, 0.76, 0.38), strength=3.2)

    bm = bmesh.new()
    # Dark mirror harbour water inside vinyl well
    add_cyl(bm, (0.0, 0.0, z_fl - 0.004), STAGE_R - 0.01, STAGE_R - 0.01, 0.012, seg=72, mi=0)
    # Miniature harbour skyline hugging the rear arc of the vinyl well
    for i in range(13):
        a = math.radians(18.0 + 144.0 * i / 12.0)
        r = 0.58 + 0.05 * (i % 2)
        h = 0.16 + 0.22 * (0.5 + 0.5 * math.sin(i * 1.4))
        xf = Matrix.Translation((r * math.cos(a), r * math.sin(a), z_fl + h * 0.5)) @ Matrix.Rotation(a + math.pi * 0.5, 4, "Z")
        add_box(bm, (0, 0, 0), (0.095, 0.085, h), mi=1, bevel=0.004, mat_xform=xf)
        add_box(bm, (0, 0, 0), (0.065, 0.088, h * 0.55), mi=6, mat_xform=xf)

    # Miniature Star Ferry gliding across the harbour basin
    add_box(bm, (0.0, -0.14, z_fl + 0.025), (0.34, 0.12, 0.045), mi=2, bevel=0.012)
    add_box(bm, (0.0, -0.14, z_fl + 0.062), (0.28, 0.105, 0.036), mi=3, bevel=0.008)
    add_box(bm, (0.0, -0.14, z_fl + 0.088), (0.22, 0.09, 0.018), mi=2)

    # Bursting golden fireworks blooming above the miniature skyline under the cinema arch
    for fx, fy, fz, rad in ((0.0, 0.36, 0.58, 0.24), (-0.34, 0.32, 0.46, 0.16), (0.34, 0.32, 0.48, 0.17)):
        center_v = Vector((fx, fy, fz))
        for k in range(16):
            th = 2.0 * math.pi * k / 16.0
            phi = 0.35 * math.sin(k * 2.1)
            dir_v = Vector((math.cos(th) * math.cos(phi), math.sin(phi) * 0.5, math.sin(th) * math.cos(phi)))
            p1 = center_v + dir_v * (rad * 0.25)
            p2 = center_v + dir_v * rad - Vector((0, 0, 0.04))
            add_tube_along_points(bm, [p1, p2], 0.006, seg=6, mi=5)

    # Right veranda celadon tea set & ship's brass bell
    add_cyl(bm, (1.92, -0.78, FLOOR_Z + 0.10), 0.14, 0.12, 0.18, seg=24, mi=2)
    add_cyl(bm, (2.22, -0.45, FLOOR_Z + 0.22), 0.09, 0.04, 0.16, seg=24, mi=4)
    # Left veranda Art Deco sleeve stand (portrait-free)
    _add_procedural_record_stand(bm, (-2.00, -0.75, FLOOR_Z), mi_frame=4, mi_sleeve=2, mi_gold=4)

    link_mesh(col, "WC_Harbour_Stage", bm, [m_water, m_tower, m_emerald, m_cream, m_brass, m_fire, m_win], smooth=True)
    _add_point_light(col, "WC_Firework_Glow", (0.0, 0.30, 0.62), 34.0, (1.0, 0.78, 0.38))


# ====================================================================== World D: Midnight Velvet Jazz Salon

def build_world_jazz(scene, title: str = "MIDNIGHT JAZZ", watermark: str = "STUDIO") -> None:
    build_cinema_turntable(scene, title=title, watermark=watermark, include_backdrop=False)
    col = make_collection(scene, "World_D_JazzSalon")
    z_fl = STAGE_Z + 0.012

    m_crimson_run = make_pbr_mat("WD_Crimson_Runner", (0.36, 0.018, 0.024), roughness=0.72)
    m_wood = make_pbr_mat("WD_Panel_Wood", (0.075, 0.028, 0.014), roughness=0.28, coat=0.40)
    m_emerald_g = make_emissive_mat("WD_Emerald_Screen", (0.14, 0.44, 0.32), strength=0.75)
    m_begonia = make_emissive_mat("WD_Begonia_Screen", (1.00, 0.84, 0.58), strength=1.55)
    m_ivory = make_pbr_mat("WD_Ivory", (0.86, 0.82, 0.76), roughness=0.14, coat=0.45)
    m_ebony = make_pbr_mat("WD_Ebony", (0.018, 0.018, 0.022), roughness=0.12, coat=0.70)
    m_brass = make_pbr_mat("WD_Brass", (0.86, 0.65, 0.28), metallic=0.95, roughness=0.20)
    m_chrome = make_pbr_mat("WD_Chrome", (0.88, 0.90, 0.94), metallic=0.98, roughness=0.12)
    m_rose = make_emissive_mat("WD_Rose_Ribbon", (1.00, 0.56, 0.62), strength=2.2)
    m_candle = make_emissive_mat("WD_Candle", (1.00, 0.84, 0.52), strength=5.4)

    bm = bmesh.new()
    # Crimson velvet table runner
    add_box(bm, (0.0, 0.0, FLOOR_Z - 0.04), (10.0, 6.4, 0.08), mi=0)
    # Rear wood-paneled jazz lounge wall + emerald/begonia illuminated glass partitions + wall sconces
    add_box(bm, (0.0, 2.55, 0.15), (9.0, 0.14, 1.35), mi=1)
    add_box(bm, (0.0, 2.58, 1.75), (2.2, 0.10, 1.85), mi=3)
    for sx in (-2.4, 2.4):
        add_box(bm, (sx, 2.55, 1.75), (2.0, 0.10, 1.85), mi=2)
        add_box(bm, (sx * 0.72, 2.42, 1.72), (0.18, 0.10, 0.28), mi=9)

    # Left vintage standing mic + portrait-free geometric Art Deco stand; right pleated lamp & cocktail coupe
    add_cyl(bm, (-2.28, 0.35, FLOOR_Z + 0.65), 0.02, 0.02, 1.30, seg=12, mi=7)
    add_cyl(bm, (-2.28, 0.35, FLOOR_Z + 1.36), 0.075, 0.068, 0.16, seg=16, mi=7)
    _add_procedural_record_stand(bm, (-1.98, -0.78, FLOOR_Z), mi_frame=6, mi_sleeve=1, mi_gold=6)

    add_cyl(bm, (2.22, -0.05, FLOOR_Z + 0.38), 0.03, 0.04, 0.66, seg=14, mi=6)
    add_cyl(bm, (2.22, -0.05, FLOOR_Z + 0.78), 0.26, 0.12, 0.28, seg=24, mi=9)
    add_cyl(bm, (1.88, -0.78, FLOOR_Z + 0.16), 0.014, 0.014, 0.26, seg=12, mi=7)
    add_cyl(bm, (1.88, -0.78, FLOOR_Z + 0.32), 0.02, 0.15, 0.10, seg=24, mi=9)

    # Miniature Vinyl Stage: Checkerboard floor + transverse gilded arch + chandelier + couple + rose ribbons
    tile = 0.14
    for ix in range(-6, 7):
        for iy in range(-6, 7):
            rx = ((ix + 0.5) - (iy + 0.5)) * tile * 0.7071
            ry = ((ix + 0.5) + (iy + 0.5)) * tile * 0.7071
            if math.hypot(rx, ry) + tile * 0.45 > STAGE_R - 0.02:
                continue
            xf = Matrix.Translation((rx, ry, z_fl - 0.005)) @ Matrix.Rotation(math.pi * 0.25, 4, "Z")
            add_box(bm, (0, 0, 0), (tile * 0.96, tile * 0.96, 0.010), mi=4 if (ix + iy) % 2 == 0 else 5, mat_xform=xf)

    rib_pts = [Vector(((-1.0 + 2.0 * i / 24.0) * 0.72, 0.0, z_fl + 0.76 * (1.0 - (-1.0 + 2.0 * i / 24.0) ** 2))) for i in range(25)]
    add_tube_along_points(bm, rib_pts, 0.012, seg=10, mi=6)
    # 2-tier chandelier
    for rad, zz, n_c in ((0.24, z_fl + 0.54, 12), (0.14, z_fl + 0.45, 8)):
        pts = [Vector((rad * math.cos(2 * math.pi * k / 40), rad * math.sin(2 * math.pi * k / 40), zz)) for k in range(41)]
        add_tube_along_points(bm, pts, 0.010, seg=8, mi=6, cap=False)
        for k in range(n_c):
            a = 2 * math.pi * k / n_c
            add_cyl(bm, (rad * math.cos(a), rad * math.sin(a), zz + 0.02), 0.008, 0.006, 0.04, seg=8, mi=9)
    # Dancing couple + sweeping rose-gold ribbon
    add_cyl(bm, (-0.035, 0.0, z_fl + 0.12), 0.024, 0.022, 0.22, seg=14, mi=7)
    add_cyl(bm, (0.035, 0.0, z_fl + 0.08), 0.072, 0.022, 0.15, seg=20, mi=0)
    prev_u = prev_d = None
    for k in range(57):
        t = k / 56.0
        ang = t * 1.8 * 2.0 * math.pi
        rad = 0.20 + 0.26 * t
        zz = z_fl + 0.06 + 0.34 * t
        w = 0.026 * math.sin(t * math.pi)
        pu = bm.verts.new((rad * math.cos(ang), rad * math.sin(ang), zz + w))
        pd = bm.verts.new((rad * math.cos(ang), rad * math.sin(ang), zz - w))
        if prev_u is not None:
            f = bm.faces.new((prev_d, pd, pu, prev_u))
            f.material_index = 8
        prev_u, prev_d = pu, pd

    link_mesh(col, "WD_World_And_Stage", bm, [m_crimson_run, m_wood, m_emerald_g, m_begonia, m_ivory, m_ebony, m_brass, m_chrome, m_rose, m_candle], smooth=True)
    _add_point_light(col, "WD_Chandelier_Light", (0.0, 0.0, 0.50), 34.0, (1.0, 0.86, 0.62))
    _add_point_light(col, "WD_TableLamp_R", (2.22, -0.05, FLOOR_Z + 0.72), 26.0, (1.0, 0.78, 0.44))


WORLD_BUILDERS = {
    "rainy_alley": (build_world_rainy_alley, "RAINY ALLEY 1992"),
    "darkroom": (build_world_darkroom, "SILVER DARKROOM"),
    "harbour": (build_world_harbour, "HARBOUR FIREWORKS"),
    "jazz": (build_world_jazz, "MIDNIGHT JAZZ"),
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
    out_img = bpy.data.images.new("Worlds4Scenes", width=fw, height=fh, alpha=False)
    out_img.pixels.foreach_set(canvas.ravel())
    out_img.filepath_raw = str(out_path.resolve())
    out_img.file_format = "JPEG" if out_path.suffix.lower() in (".jpg", ".jpeg") else "PNG"
    out_img.save()
    bpy.data.images.remove(out_img)


def main() -> int:
    args = parse_args()
    w_str, h_str = args.tile_res.lower().split("x")
    tw, th = int(w_str), int(h_str)

    if args.world != "all":
        builder, default_title = WORLD_BUILDERS[args.world]
        bpy.ops.wm.read_factory_settings(use_empty=True)
        S = bpy.context.scene
        setup_cinema_cycles(S, samples=args.samples, res_x=tw, res_y=th)
        setup_fog_glow_compositor(S, threshold=2.1, strength=0.25)
        builder(S, title=args.title or default_title, watermark=args.watermark)
        _setup_hero_camera(S)
        if args.out is not None:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            bpy.ops.wm.save_as_mainfile(filepath=str(args.out.resolve()), compress=True)
            print(f"[cinema_worlds] Saved {args.world} -> {args.out.resolve()}")
        if args.render_preview is not None:
            S.render.image_settings.file_format = "PNG"
            args.render_preview.parent.mkdir(parents=True, exist_ok=True)
            S.render.filepath = str(args.render_preview.resolve())
            bpy.ops.render.render(write_still=True)
        return 0

    out_path = args.render_showcase or Path("./worlds_4scenes_2x2.jpg")
    tmp_dir = out_path.parent / "_tmp_4worlds"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    tiles: List[Path] = []
    for idx, key in enumerate(("rainy_alley", "darkroom", "harbour", "jazz")):
        builder, default_title = WORLD_BUILDERS[key]
        bpy.ops.wm.read_factory_settings(use_empty=True)
        S = bpy.context.scene
        setup_cinema_cycles(S, samples=args.samples, res_x=tw, res_y=th)
        setup_fog_glow_compositor(S, threshold=2.1, strength=0.25)
        builder(S, title=default_title, watermark=args.watermark)
        _setup_hero_camera(S)
        tp = tmp_dir / f"world_{idx:02d}_{key}.png"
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
    print(f"[cinema_worlds] Saved 4-world 2x2 showcase -> {out_path.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
