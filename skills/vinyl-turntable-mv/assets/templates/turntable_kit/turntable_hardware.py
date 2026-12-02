"""Parameterized procedural Blender vinyl turntable hardware kit.

Distilled from a production Blender 5.3 miniature turntable MV pipeline with strict
mechanical & clearance contracts so any miniature diorama sits cleanly on the record:

Coordinate & Clearance Contract (``DEFAULT_COORDS``):
- Plinth footprint:    W = 3.00 (X: -1.50..+1.50), D = 2.48 (Y: -1.26..+1.22, cy = -0.02)
- Desk floor plane:    z = -0.470 (4 corner feet land cleanly at z = -0.470)
- Plinth top deck:     z = -0.050 (recessed platter well r = 1.052, depth 0.015 to z = -0.065)
- Platter bronze rim:  r = 1.000..1.045, z = -0.050..+0.002 (72 strobe dots)
- Vinyl record disc:   r = 0.000..1.000, z = -0.020.. 0.000 (top flush at Z0 = 0.000)
- Outer stage ring:    r = 0.970..1.300, z = +0.004..+0.012 (8 sectors at 45 deg, optional)
- Corner controls:     all knobs/switches/sliders strictly satisfy sqrt(x^2 + y^2) > 1.38 > 1.33
- Tonearm gimbal:      root @ (1.36, 1.08, -0.05), yaw @ local z=+0.110 (Z-rot),
                       lift @ (0,0,0) (Y-pitch); exact stylus landing IK to (head_r, head_deg, z=0.004)
- Front VU meter bay:  16 individually addressable LED bars (obj.color[0] in [0..1])
"""

from __future__ import annotations

import math
import os
from pathlib import Path
from typing import Sequence

import bmesh
import bpy
from mathutils import Matrix, Vector

from .primitives import (
    add_ao_weather,
    arc_strip,
    box,
    cyl,
    fresh_material,
    get_collection,
    lathe,
    lathe_ring_closed,
    obj_from_bm,
    proc_pbr,
    radial_bar_polar,
    segment_bar,
    sphere,
    tube_sweep,
)

DEFAULT_COORDS = {
    "plinth_w": 3.00,
    "plinth_d": 2.48,
    "plinth_cy": -0.02,
    "z_floor": -0.470,
    "z_deck": -0.050,
    "z_well": -0.065,
    "r_well": 1.052,
    "r_vinyl": 1.000,
    "z_vinyl_top": 0.000,
    "r_platter_out": 1.045,
    "r_stage_in": 0.970,
    "r_stage_out": 1.300,
    "arm_pivot": (1.36, 1.08, -0.050),
    "arm_head_r": 1.318,
    "arm_head_deg": 8.0,
}


# ====================================================================== Theme Materials
def build_hardware_materials(
    *,
    prefix: str = "TT_",
    lacquer_dark=(0.005, 0.007, 0.015),
    lacquer_light=(0.014, 0.019, 0.036),
    wood_dark=(0.016, 0.007, 0.006),
    wood_light=(0.044, 0.018, 0.013),
    bronze_dark=(0.145, 0.105, 0.056),
    bronze_light=(0.310, 0.218, 0.112),
    gold_rgb=(0.86, 0.59, 0.22),
    accent_rgb=(0.24, 0.015, 0.012),
    led_gold_em=(1.0, 0.68, 0.24),
    led_peak_em=(1.0, 0.14, 0.06),
) -> dict:
    """Create a complete AgX-calibrated Cycles PBR material palette for the turntable."""
    M = {}

    # 1. Obsidian piano lacquer (mid chassis)
    m, nt, N, L, p = fresh_material(f"{prefix}ObsidianLacquer")
    tc = N.new("ShaderNodeTexCoord")
    mp = N.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.6, 8.0, 2.2)
    L.new(tc.outputs["Object"], mp.inputs["Vector"])
    nz = N.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 18.0
    nz.inputs["Detail"].default_value = 7.0
    nz.inputs["Roughness"].default_value = 0.58
    nz.inputs["Distortion"].default_value = 0.65
    L.new(mp.outputs["Vector"], nz.inputs["Vector"])
    cr = N.new("ShaderNodeValToRGB")
    cr.color_ramp.elements[0].position = 0.25
    cr.color_ramp.elements[0].color = (*lacquer_dark, 1.0)
    cr.color_ramp.elements[1].position = 0.80
    cr.color_ramp.elements[1].color = (*lacquer_light, 1.0)
    L.new(nz.outputs["Fac"], cr.inputs["Fac"])
    bp = N.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = 0.04
    bp.inputs["Distance"].default_value = 0.0006
    L.new(nz.outputs["Fac"], bp.inputs["Height"])
    add_ao_weather(nt, N, L, cr.outputs["Color"], p, ao_dist=0.065, ao_amt=0.72, edge_wear=0.05, rough_val=0.16, shader_bevel=0.0022, normal_in=bp.outputs["Normal"])
    p.inputs["Coat Weight"].default_value = 0.92
    p.inputs["Coat Roughness"].default_value = 0.055
    M["obsidian_lacquer"] = m

    # 2. Dark rosewood top deck
    m, nt, N, L, p = fresh_material(f"{prefix}DarkRosewood")
    tc = N.new("ShaderNodeTexCoord")
    mp = N.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.4, 9.5, 2.0)
    L.new(tc.outputs["Object"], mp.inputs["Vector"])
    nz = N.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 14.0
    nz.inputs["Detail"].default_value = 8.0
    nz.inputs["Roughness"].default_value = 0.62
    nz.inputs["Distortion"].default_value = 1.1
    L.new(mp.outputs["Vector"], nz.inputs["Vector"])
    cr = N.new("ShaderNodeValToRGB")
    cr.color_ramp.elements[0].position = 0.22
    cr.color_ramp.elements[0].color = (*wood_dark, 1.0)
    cr.color_ramp.elements[1].position = 0.78
    cr.color_ramp.elements[1].color = (*wood_light, 1.0)
    L.new(nz.outputs["Fac"], cr.inputs["Fac"])
    bp = N.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = 0.08
    bp.inputs["Distance"].default_value = 0.0008
    L.new(nz.outputs["Fac"], bp.inputs["Height"])
    add_ao_weather(nt, N, L, cr.outputs["Color"], p, ao_dist=0.06, ao_amt=0.75, edge_wear=0.08, rough_val=0.26, shader_bevel=0.0020, normal_in=bp.outputs["Normal"])
    p.inputs["Coat Weight"].default_value = 0.68
    p.inputs["Coat Roughness"].default_value = 0.095
    M["dark_rosewood"] = m

    # 3. Cast antique bronze
    m, nt, N, L, p = fresh_material(f"{prefix}AntiqueBronze")
    tc = N.new("ShaderNodeTexCoord")
    nz = N.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 38.0
    nz.inputs["Detail"].default_value = 9.0
    nz.inputs["Roughness"].default_value = 0.65
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    cr = N.new("ShaderNodeValToRGB")
    cr.color_ramp.elements[0].position = 0.22
    cr.color_ramp.elements[0].color = (*bronze_dark, 1.0)
    cr.color_ramp.elements[1].position = 0.80
    cr.color_ramp.elements[1].color = (*bronze_light, 1.0)
    L.new(nz.outputs["Fac"], cr.inputs["Fac"])
    bp = N.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = 0.16
    bp.inputs["Distance"].default_value = 0.0010
    L.new(nz.outputs["Fac"], bp.inputs["Height"])
    add_ao_weather(nt, N, L, cr.outputs["Color"], p, ao_dist=0.055, ao_amt=0.78, edge_wear=0.22, rough_val=0.34, shader_bevel=0.0014, normal_in=bp.outputs["Normal"])
    p.inputs["Metallic"].default_value = 1.0
    M["antique_bronze"] = m

    # 4. Radially brushed lathe bronze (platter rim & tonearm collars)
    m, nt, N, L, p = fresh_material(f"{prefix}BrushedBronze")
    tc = N.new("ShaderNodeTexCoord")
    wv = N.new("ShaderNodeTexWave")
    wv.wave_type = "RINGS"
    wv.rings_direction = "Z"
    wv.inputs["Scale"].default_value = 240.0
    wv.inputs["Distortion"].default_value = 1.4
    wv.inputs["Detail"].default_value = 4.0
    L.new(tc.outputs["Object"], wv.inputs["Vector"])
    nz = N.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 26.0
    nz.inputs["Detail"].default_value = 7.0
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    cm = N.new("ShaderNodeMix")
    cm.data_type = "RGBA"
    cm.inputs[6].default_value = (0.19, 0.118, 0.056, 1.0)
    cm.inputs[7].default_value = (0.31, 0.205, 0.102, 1.0)
    L.new(nz.outputs["Fac"], cm.inputs["Factor"])
    rm = N.new("ShaderNodeMapRange")
    rm.clamp = True
    rm.inputs["To Min"].default_value = 0.20
    rm.inputs["To Max"].default_value = 0.34
    L.new(wv.outputs["Fac"], rm.inputs["Value"])
    bp = N.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = 0.08
    bp.inputs["Distance"].default_value = 0.0005
    L.new(wv.outputs["Fac"], bp.inputs["Height"])
    add_ao_weather(nt, N, L, cm.outputs[2], p, ao_dist=0.045, ao_amt=0.65, edge_wear=0.08, rough_sock=rm.outputs["Result"], shader_bevel=0.0009, normal_in=bp.outputs["Normal"])
    p.inputs["Metallic"].default_value = 1.0
    if "Anisotropic" in p.inputs:
        p.inputs["Anisotropic"].default_value = 0.45
    if "Tangent" in p.inputs:
        tg = N.new("ShaderNodeTangent")
        tg.direction_type = "RADIAL"
        tg.axis = "Z"
        L.new(tg.outputs["Tangent"], p.inputs["Tangent"])
    M["brushed_bronze"] = m

    # 5. Inlaid champagne gold (strobe dots, trim lines, dividers, embossed plaque)
    M["inlaid_gold"] = proc_pbr(
        f"{prefix}InlaidGold", gold_rgb,
        rough=0.20, metal=1.0, noise=0.08, nscale=72.0, bump=0.05,
        ao_dist=0.035, ao_amt=0.48, edge_wear=0.06, shader_bevel=0.0007,
    )
    M["dark_bronze_recess"] = proc_pbr(
        f"{prefix}DarkBronzeRecess", (0.048, 0.032, 0.018),
        rough=0.44, metal=0.92, noise=0.18, nscale=45.0, bump=0.14,
        ao_dist=0.04, ao_amt=0.80, edge_wear=0.10, shader_bevel=0.0008,
    )
    M["dark_slate"] = proc_pbr(
        f"{prefix}DarkSlate", (0.028, 0.032, 0.042),
        rough=0.68, metal=0.0, noise=0.22, nscale=34.0, bump=0.24,
        ao_dist=0.06, ao_amt=0.78, edge_wear=0.14, shader_bevel=0.0020,
    )
    M["crimson_lacquer"] = proc_pbr(
        f"{prefix}CrimsonLacquer", accent_rgb,
        rough=0.20, metal=0.0, noise=0.12, nscale=60.0, bump=0.05,
        coat=0.88, coat_rough=0.07, ao_dist=0.04, ao_amt=0.62, edge_wear=0.08, shader_bevel=0.0009,
    )
    M["velvet"] = proc_pbr(
        f"{prefix}Velvet", accent_rgb,
        rough=0.92, metal=0.0, noise=0.16, nscale=220.0, bump=0.24,
        ao_dist=0.03, ao_amt=0.68, edge_wear=0.0, shader_bevel=0.0005,
    )
    p_vel = next(n for n in M["velvet"].node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    if "Sheen Weight" in p_vel.inputs:
        p_vel.inputs["Sheen Weight"].default_value = 0.85
    M["jade"] = proc_pbr(
        f"{prefix}Jade", (0.12, 0.24, 0.21),
        rough=0.16, metal=0.0, noise=0.18, nscale=28.0, bump=0.04,
        coat=0.80, coat_rough=0.06, ao_dist=0.03, ao_amt=0.45, edge_wear=0.04, shader_bevel=0.0008,
    )
    M["matte_stage"] = proc_pbr(
        f"{prefix}MatteStage", (0.007, 0.011, 0.024),
        rough=0.44, metal=0.0, noise=0.10, nscale=28.0, bump=0.06,
        coat=0.26, coat_rough=0.24, ao_dist=0.045, ao_amt=0.76, edge_wear=0.04, shader_bevel=0.0008,
    )
    M["vinyl_label"] = proc_pbr(
        f"{prefix}VinylLabel", (0.008, 0.011, 0.025),
        rough=0.28, metal=0.0, noise=0.08, nscale=32.0, bump=0.04,
        coat=0.45, coat_rough=0.14, ao_dist=0.03, ao_amt=0.55, edge_wear=0.0, shader_bevel=0.0005,
    )

    # 6. Physical Anisotropic Micro-Groove Vinyl Shader (dual-fan specular + track bands + silent gaps)
    m_vn, nt, N, L, p = fresh_material(f"{prefix}VinylGrooves")
    tc = N.new("ShaderNodeTexCoord")
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(tc.outputs["Object"], sep.inputs[0])
    comb_xy = N.new("ShaderNodeCombineXYZ")
    L.new(sep.outputs["X"], comb_xy.inputs["X"])
    L.new(sep.outputs["Y"], comb_xy.inputs["Y"])
    r_len = N.new("ShaderNodeVectorMath")
    r_len.operation = "LENGTH"
    L.new(comb_xy.outputs["Vector"], r_len.inputs[0])

    # Groove active band: r = 0.355 .. 0.968 (smooth lead-in and run-out margins)
    m_in = N.new("ShaderNodeMapRange")
    m_in.clamp = True
    m_in.inputs["From Min"].default_value = 0.348
    m_in.inputs["From Max"].default_value = 0.362
    L.new(r_len.outputs["Value"], m_in.inputs["Value"])
    m_out = N.new("ShaderNodeMapRange")
    m_out.clamp = True
    m_out.inputs["From Min"].default_value = 0.962
    m_out.inputs["From Max"].default_value = 0.976
    m_out.inputs["To Min"].default_value = 1.0
    m_out.inputs["To Max"].default_value = 0.0
    L.new(r_len.outputs["Value"], m_out.inputs["Value"])
    zone_mask = N.new("ShaderNodeMath")
    zone_mask.operation = "MULTIPLY"
    L.new(m_in.outputs["Result"], zone_mask.inputs[0])
    L.new(m_out.outputs["Result"], zone_mask.inputs[1])

    # Concentric acoustic track density variation + smooth track-gap bands
    r_vec = N.new("ShaderNodeCombineXYZ")
    L.new(r_len.outputs["Value"], r_vec.inputs["X"])
    L.new(r_len.outputs["Value"], r_vec.inputs["Y"])
    nz_band = N.new("ShaderNodeTexNoise")
    nz_band.inputs["Scale"].default_value = 38.0
    nz_band.inputs["Detail"].default_value = 3.0
    nz_band.inputs["Roughness"].default_value = 0.45
    L.new(r_vec.outputs["Vector"], nz_band.inputs["Vector"])

    wv_gap = N.new("ShaderNodeTexWave")
    wv_gap.wave_type = "RINGS"
    wv_gap.rings_direction = "Z"
    wv_gap.inputs["Scale"].default_value = 14.0
    wv_gap.inputs["Distortion"].default_value = 0.0
    L.new(tc.outputs["Object"], wv_gap.inputs["Vector"])
    gap_mask = N.new("ShaderNodeMapRange")
    gap_mask.clamp = True
    gap_mask.inputs["From Min"].default_value = 0.06
    gap_mask.inputs["From Max"].default_value = 0.16
    L.new(wv_gap.outputs["Fac"], gap_mask.inputs["Value"])

    groove_amp = N.new("ShaderNodeMath")
    groove_amp.operation = "MULTIPLY"
    L.new(zone_mask.outputs[0], groove_amp.inputs[0])
    L.new(gap_mask.outputs["Result"], groove_amp.inputs[1])

    wv_micro = N.new("ShaderNodeTexWave")
    wv_micro.wave_type = "RINGS"
    wv_micro.rings_direction = "Z"
    wv_micro.inputs["Scale"].default_value = 340.0
    wv_micro.inputs["Detail"].default_value = 1.0
    wv_micro.inputs["Distortion"].default_value = 0.0
    L.new(tc.outputs["Object"], wv_micro.inputs["Vector"])

    bc_mix = N.new("ShaderNodeMix")
    bc_mix.data_type = "RGBA"
    bc_mix.inputs[6].default_value = (0.0042, 0.0046, 0.0070, 1.0)
    bc_mix.inputs[7].default_value = (0.0110, 0.0125, 0.0185, 1.0)
    L.new(nz_band.outputs["Fac"], bc_mix.inputs["Factor"])
    L.new(bc_mix.outputs[2], p.inputs["Base Color"])

    p.inputs["Metallic"].default_value = 0.0
    p.inputs["IOR"].default_value = 1.54
    if "Specular IOR Level" in p.inputs:
        p.inputs["Specular IOR Level"].default_value = 0.68

    r_band = N.new("ShaderNodeMapRange")
    r_band.clamp = True
    r_band.inputs["To Min"].default_value = 0.13
    r_band.inputs["To Max"].default_value = 0.25
    L.new(nz_band.outputs["Fac"], r_band.inputs["Value"])
    r_final = N.new("ShaderNodeMix")
    r_final.data_type = "FLOAT"
    r_final.inputs[2].default_value = 0.065
    L.new(groove_amp.outputs[0], r_final.inputs[0])
    L.new(r_band.outputs["Result"], r_final.inputs[3])
    L.new(r_final.outputs[0], p.inputs["Roughness"])

    if "Anisotropic" in p.inputs:
        aniso = N.new("ShaderNodeMath")
        aniso.operation = "MULTIPLY"
        aniso.inputs[1].default_value = 0.84
        L.new(groove_amp.outputs[0], aniso.inputs[0])
        L.new(aniso.outputs[0], p.inputs["Anisotropic"])
    if "Tangent" in p.inputs:
        tg = N.new("ShaderNodeTangent")
        tg.direction_type = "RADIAL"
        tg.axis = "Z"
        L.new(tg.outputs["Tangent"], p.inputs["Tangent"])

    p.inputs["Coat Weight"].default_value = 0.58
    p.inputs["Coat Roughness"].default_value = 0.045
    bump_h = N.new("ShaderNodeMath")
    bump_h.operation = "MULTIPLY"
    L.new(wv_micro.outputs["Fac"], bump_h.inputs[0])
    L.new(groove_amp.outputs[0], bump_h.inputs[1])
    bp = N.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = 0.24
    bp.inputs["Distance"].default_value = 0.00045
    L.new(bump_h.outputs[0], bp.inputs["Height"])
    L.new(bp.outputs["Normal"], p.inputs["Normal"])
    M["vinyl_grooves"] = m_vn

    # 7. ObjectInfo-driven VU LED shaders (obj.color[0] in [0..1] controls emission & tint)
    def _led_mat(mname, off_bc, on_bc, em_col, em_gain):
        lm, lnt, lN, lL, lp = fresh_material(mname)
        oi = lN.new("ShaderNodeObjectInfo")
        sp = lN.new("ShaderNodeSeparateColor")
        lL.new(oi.outputs["Color"], sp.inputs[0])
        mx = lN.new("ShaderNodeMix")
        mx.data_type = "RGBA"
        lL.new(sp.outputs[0], mx.inputs["Factor"])
        mx.inputs[6].default_value = (*off_bc, 1.0)
        mx.inputs[7].default_value = (*on_bc, 1.0)
        lL.new(mx.outputs[2], lp.inputs["Base Color"])
        lp.inputs["Roughness"].default_value = 0.18
        lp.inputs["Coat Weight"].default_value = 0.88
        lp.inputs["Coat Roughness"].default_value = 0.05
        lp.inputs["Emission Color"].default_value = (*em_col, 1.0)
        em_m = lN.new("ShaderNodeMath")
        em_m.operation = "MULTIPLY"
        lL.new(sp.outputs[0], em_m.inputs[0])
        em_m.inputs[1].default_value = em_gain
        lL.new(em_m.outputs[0], lp.inputs["Emission Strength"])
        return lm

    M["vu_led"] = _led_mat(f"{prefix}VU_LED", (0.035, 0.022, 0.010), (0.48, 0.28, 0.08), led_gold_em, 4.8)
    M["vu_led_peak"] = _led_mat(f"{prefix}VU_LEDPeak", (0.045, 0.010, 0.008), (0.55, 0.06, 0.03), led_peak_em, 5.5)

    # 8. Power pilot jewel + matte black/gold plaque
    m_pwr, _, _, _, p = fresh_material(f"{prefix}PowerJewel")
    p.inputs["Base Color"].default_value = (0.55, 0.03, 0.015, 1.0)
    p.inputs["Roughness"].default_value = 0.08
    p.inputs["Coat Weight"].default_value = 1.0
    p.inputs["Emission Color"].default_value = (1.0, 0.11, 0.03, 1.0)
    p.inputs["Emission Strength"].default_value = 4.6
    M["power_jewel"] = m_pwr

    m_pb, _, _, _, p = fresh_material(f"{prefix}PlaqueBlack")
    p.inputs["Base Color"].default_value = (0.004, 0.005, 0.008, 1.0)
    p.inputs["Roughness"].default_value = 0.68
    p.inputs["Specular IOR Level"].default_value = 0.15
    M["plaque_black"] = m_pb

    m_pg, _, _, _, p = fresh_material(f"{prefix}PlaqueGold")
    p.inputs["Base Color"].default_value = (0.96, 0.68, 0.22, 1.0)
    p.inputs["Metallic"].default_value = 0.55
    p.inputs["Roughness"].default_value = 0.28
    p.inputs["Coat Weight"].default_value = 0.35
    p.inputs["Emission Color"].default_value = (1.0, 0.54, 0.10, 1.0)
    p.inputs["Emission Strength"].default_value = 0.55
    M["plaque_gold"] = m_pg

    return M


def _load_font_safe(font_path: str | Path | None):
    if font_path and os.path.isfile(str(font_path)):
        try:
            return bpy.data.fonts.load(str(font_path), check_existing=True)
        except Exception:
            pass
    return None


def _add_rect_ring_well(bm, w: float, d: float, cy: float, z_bot: float, z_top: float, r_well: float, seg: int = 96, mi_outer: int = 0, mi_well: int = 1):
    """Build top deck slab with a real cylindrical recessed platter well centered at (0, 0)."""
    hx, hy = w * 0.5, d * 0.5
    top_in = []
    bot_in = []
    top_out = []
    bot_out = []
    for k in range(seg):
        a = 2.0 * math.pi * k / seg
        ca, sa = math.cos(a), math.sin(a)
        # Inner well circle at (0, 0)
        top_in.append(bm.verts.new((r_well * ca, r_well * sa, z_top)))
        bot_in.append(bm.verts.new((r_well * ca, r_well * sa, z_bot)))
        # Ray intersection from (0, 0) to outer rectangle [-hx..hx] x [cy-hy..cy+hy]
        tx = (hx / abs(ca)) if abs(ca) > 1e-6 else 1e9
        ty_lim = (cy + hy) if sa >= 0 else abs(cy - hy)
        ty = (ty_lim / abs(sa)) if abs(sa) > 1e-6 else 1e9
        t = min(tx, ty)
        ox, oy = t * ca, t * sa
        top_out.append(bm.verts.new((ox, oy, z_top)))
        bot_out.append(bm.verts.new((ox, oy, z_bot)))

    for k in range(seg):
        kn = (k + 1) % seg
        # Top annular deck surface
        f_top = bm.faces.new((top_in[k], top_out[k], top_out[kn], top_in[kn]))
        f_top.material_index = mi_outer
        # Outer perimeter wall
        f_out = bm.faces.new((bot_out[k], bot_out[kn], top_out[kn], top_out[k]))
        f_out.material_index = mi_outer
        # Inner cylindrical platter well wall
        f_in = bm.faces.new((top_in[k], top_in[kn], bot_in[kn], bot_in[k]))
        f_in.material_index = mi_well
        # Bottom cap ring
        f_bot = bm.faces.new((bot_out[k], bot_in[k], bot_in[kn], bot_out[kn]))
        f_bot.material_index = mi_outer

    # Solid recessed well floor
    f_wf = bm.faces.new(bot_in)
    f_wf.material_index = mi_well


# ====================================================================== 1. Plinth + Front Fascia + VU + Controls
def build_plinth(
    M: dict,
    *,
    name: str = "TT_Plinth",
    plaque_text: str = "VINYL STAGE",
    watermark_text: str = "STUDIO",
    font_path: str | Path | None = None,
    n_vu_bars: int = 16,
    loc=(0.0, 0.0, 0.0),
    rot_z: float = 0.0,
    scale: float = 1.0,
    parent=None,
) -> dict:
    """Build stepped lacquer-and-bronze turntable plinth with recessed well, VU bay, and controls."""
    col = get_collection()
    root = bpy.data.objects.new(name, None)
    col.objects.link(root)
    if parent is not None:
        root.parent = parent
    root.location = tuple(loc)
    root.rotation_euler = (0.0, 0.0, rot_z)
    root.scale = (scale, scale, scale)

    W, D, cy = DEFAULT_COORDS["plinth_w"], DEFAULT_COORDS["plinth_d"], DEFAULT_COORDS["plinth_cy"]
    z_floor, z_deck, z_well = DEFAULT_COORDS["z_floor"], DEFAULT_COORDS["z_deck"], DEFAULT_COORDS["z_well"]
    r_well = DEFAULT_COORDS["r_well"]

    # 1A. Four corner feet landing cleanly at z = z_floor (-0.470)
    bm_ft = bmesh.new()
    for sx in (-1.28, 1.28):
        for sy in (-1.04, 1.00):
            prof = [
                (0.115, z_floor),
                (0.125, z_floor + 0.016),
                (0.095, z_floor + 0.040),
                (0.110, z_floor + 0.068),
                (0.132, z_floor + 0.082),
            ]
            lathe(bm_ft, prof, seg=24, mi=0, center=(sx, sy, 0.0), smooth=True)
            cyl(bm_ft, (sx, sy, z_floor + 0.036), 0.104, 0.008, seg=24, mi=1)
    feet = obj_from_bm(f"{name}_Feet", bm_ft, [M["antique_bronze"], M["inlaid_gold"]], bevel=0.0008, parent=root)

    # 1B. Multi-tier stepped plinth body with real recessed platter well
    bm_body = bmesh.new()
    # Lower slate plinth base (z = -0.392 .. -0.312)
    box(bm_body, (0.0, cy, -0.392), (W - 0.14, D - 0.14, 0.080), mi=3, taper=0.03)
    # Recessed bronze shadow waist (z = -0.312 .. -0.292)
    box(bm_body, (0.0, cy, -0.312), (W - 0.18, D - 0.18, 0.020), mi=2)
    # Main piano-black obsidian lacquer cabinet (z = -0.292 .. -0.072)
    box(bm_body, (0.0, cy, -0.292), (W, D, 0.220), mi=0)
    # Upper & lower gold inlay waist bands
    box(bm_body, (0.0, cy, -0.284), (W + 0.008, D + 0.008, 0.007), mi=4)
    box(bm_body, (0.0, cy, -0.079), (W + 0.008, D + 0.008, 0.007), mi=4)
    # Corner bronze brackets
    for sx in (-1, 1):
        for sy in (-1, 1):
            bx = sx * (W * 0.5 - 0.022)
            by = cy + sy * (D * 0.5 - 0.022)
            box(bm_body, (bx, by, -0.294), (0.056, 0.056, 0.224), mi=2)
            sphere(bm_body, (sx * (W * 0.5 + 0.006), cy + sy * (D * 0.5 - 0.014), -0.182), 0.006, mi=4, seg=8)
    # Top dark rosewood deck slab (z = -0.065 .. -0.050) with circular recessed platter well
    _add_rect_ring_well(bm_body, W - 0.02, D - 0.02, cy, z_well, z_deck, r_well, seg=96, mi_outer=1, mi_well=2)
    # Bronze trim collar around platter well rim
    lathe_ring_closed(
        bm_body,
        [(r_well, z_well), (r_well + 0.016, z_well), (r_well + 0.016, z_deck + 0.002), (r_well, z_deck + 0.002)],
        seg=96,
        mi_per_seg=[2, 2, 4, 2],
    )
    body = obj_from_bm(
        f"{name}_Body",
        bm_body,
        [M["obsidian_lacquer"], M["dark_rosewood"], M["antique_bronze"], M["dark_slate"], M["inlaid_gold"]],
        bevel=0.0014,
        parent=root,
    )

    # 1C. Front fascia: left 3D plaque + center 16-bar VU meter bay + power jewel + right watermark
    y_wall = cy - D * 0.5  # -1.260
    z_mid = -0.182
    bm_fa = bmesh.new()
    # Left title plaque frame
    pq_cx, pq_w, pq_h = -0.82, 0.64, 0.116
    box(bm_fa, (pq_cx, y_wall - 0.012, z_mid - pq_h * 0.5), (pq_w, 0.024, pq_h), mi=0)
    box(bm_fa, (pq_cx, y_wall - 0.017, z_mid - (pq_h - 0.016) * 0.5), (pq_w - 0.018, 0.016, pq_h - 0.016), mi=1)
    box(bm_fa, (pq_cx, y_wall - 0.020, z_mid - (pq_h - 0.026) * 0.5), (pq_w - 0.028, 0.012, pq_h - 0.026), mi=2)

    # Center recessed 16-segment VU bay
    lb_cx, lb_w, lb_h, lb_d = 0.04, 0.78, 0.072, 0.026
    inner_w, inner_h = lb_w - 0.036, lb_h - 0.024
    box(bm_fa, (lb_cx, y_wall - 0.010, z_mid - lb_h * 0.5), (lb_w, lb_d, lb_h), mi=0)
    box(bm_fa, (lb_cx, y_wall - 0.016, z_mid - inner_h * 0.5), (inner_w + 0.008, 0.014, inner_h + 0.008), mi=2)
    # 15 crisp bronze dividers between 16 VU slots
    slot_step = inner_w / float(n_vu_bars)
    for i in range(1, n_vu_bars):
        dx = lb_cx - inner_w * 0.5 + slot_step * i
        box(bm_fa, (dx, y_wall - 0.019, z_mid - inner_h * 0.5), (0.0045, 0.012, inner_h), mi=0)

    # Power pilot jewel (between VU bay and watermark)
    pwr_x = 0.58
    cyl(bm_fa, (pwr_x, y_wall - 0.016, z_mid), 0.022, 0.014, seg=20, mi=0, axis="Y")
    cyl(bm_fa, (pwr_x, y_wall - 0.020, z_mid), 0.016, 0.008, seg=20, mi=1, axis="Y")
    sphere(bm_fa, (pwr_x, y_wall - 0.025, z_mid), 0.012, mi=3, seg=14)

    # Right maker watermark frame
    wm_cx, wm_w, wm_h = 0.96, 0.44, 0.092
    box(bm_fa, (wm_cx, y_wall - 0.012, z_mid - wm_h * 0.5), (wm_w, 0.024, wm_h), mi=0)
    box(bm_fa, (wm_cx, y_wall - 0.017, z_mid - (wm_h - 0.014) * 0.5), (wm_w - 0.016, 0.016, wm_h - 0.014), mi=1)
    box(bm_fa, (wm_cx, y_wall - 0.020, z_mid - (wm_h - 0.022) * 0.5), (wm_w - 0.024, 0.012, wm_h - 0.022), mi=2)

    fascia = obj_from_bm(
        f"{name}_Fascia",
        bm_fa,
        [M["antique_bronze"], M["inlaid_gold"], M["plaque_black"], M["power_jewel"]],
        bevel=0.0008,
        parent=root,
    )

    # 3D embossed text for plaque and watermark
    fnt = _load_font_safe(font_path)

    def _add_plaque_text(obj_name: str, text_str: str, cx: float, base_size: float, max_w: float):
        if not text_str:
            return None
        # Estimate glyph width (CJK wide=1.0, ASCII narrow=0.62) and auto-fit cleanly inside bezel
        eff_chars = sum(1.0 if ord(ch) > 127 else 0.62 for ch in text_str)
        fit_size = min(base_size, (max_w * 0.86) / max(1.0, eff_chars))
        cu = bpy.data.curves.new(obj_name, "FONT")
        cu.body = text_str
        if fnt is not None:
            cu.font = fnt
        cu.size = fit_size
        cu.space_character = 1.06
        cu.align_x = "CENTER"
        cu.align_y = "CENTER"
        cu.extrude = 0.0034
        cu.bevel_depth = 0.0003
        cu.bevel_resolution = 1
        cu.materials.append(M["plaque_gold"])
        to = bpy.data.objects.new(obj_name, cu)
        col.objects.link(to)
        to.parent = fascia
        to.location = (cx, y_wall - 0.0255, z_mid - 0.002)
        to.rotation_euler = (math.pi * 0.5, 0.0, 0.0)
        return to

    _add_plaque_text(f"{name}_PlaqueText", plaque_text, pq_cx, 0.068, pq_w - 0.04)
    _add_plaque_text(f"{name}_WatermarkText", watermark_text, wm_cx, 0.056, wm_w - 0.04)

    # 16 individually addressable hardware VU LED bars (00..13 gold, 14..15 crimson peak)
    led_bars = []
    bar_w = slot_step - 0.010
    bar_h = inner_h - 0.008
    bar_d = 0.008
    peak_start = max(0, n_vu_bars - 2)
    default_preview = [1.0] * max(0, n_vu_bars - 3) + [0.92, 0.85, 0.04]
    for i in range(n_vu_bars):
        bx = lb_cx - inner_w * 0.5 + slot_step * (i + 0.5)
        bm_b = bmesh.new()
        box(bm_b, (0.0, 0.0, -bar_h * 0.5), (bar_w, bar_d, bar_h), mi=0, taper=0.06)
        b_mat = M["vu_led_peak"] if i >= peak_start else M["vu_led"]
        b_obj = obj_from_bm(f"{name}_VU_{i:02d}", bm_b, [b_mat], bevel=0.0010, parent=root)
        b_obj.location = (bx, y_wall - 0.021, z_mid)
        lv = default_preview[i] if i < len(default_preview) else 0.5
        b_obj.color = (lv, 1.0, 1.0, 1.0)
        led_bars.append(b_obj)

    # 1D. Right-front control cluster (all strictly r > 1.38 > 1.33 for zero outer-ring collision!)
    ctrl_root = bpy.data.objects.new(f"{name}_Controls", None)
    col.objects.link(ctrl_root)
    ctrl_root.parent = root

    # Control 1: Rotary drum knob @ (1.24, -0.96) -> r = 1.568
    bm_k = bmesh.new()
    cyl(bm_k, (0.0, 0.0, 0.0), 0.116, 0.007, seg=36, r2=0.110, mi=0)
    for k in range(12):
        a = math.radians(-135.0 + k * 270.0 / 11.0)
        box(bm_k, (math.cos(a) * 0.104, math.sin(a) * 0.104, 0.006), (0.012, 0.0036, 0.0030), rot=a, mi=1)
    lathe(bm_k, [(0.072, 0.008), (0.080, 0.024), (0.083, 0.040), (0.080, 0.056), (0.072, 0.068)], seg=32, mi=2)
    cyl(bm_k, (0.0, 0.0, 0.038), 0.0845, 0.0045, seg=32, mi=1)
    for z_st in (0.018, 0.058):
        for k in range(16):
            a = 2.0 * math.pi * k / 16.0
            sphere(bm_k, (math.cos(a) * 0.0785, math.sin(a) * 0.0785, z_st), 0.0046, mi=1, seg=8)
    cyl(bm_k, (0.0, 0.0, 0.067), 0.073, 0.009, seg=32, r2=0.066, mi=0)
    ang_ptr = math.radians(135.0)
    box(bm_k, (math.cos(ang_ptr) * 0.028, math.sin(ang_ptr) * 0.028, 0.078), (0.052, 0.009, 0.0055), rot=ang_ptr, mi=1)
    knob = obj_from_bm(f"{name}_RotaryKnob", bm_k, [M["antique_bronze"], M["inlaid_gold"], M["crimson_lacquer"]], bevel=0.0007, parent=ctrl_root)
    knob.location = (1.24, -0.96, z_deck)

    # Control 2: Toggle switch @ (1.00, -1.07) -> r = 1.465
    bm_t = bmesh.new()
    box(bm_t, (0.0, 0.0, 0.0), (0.112, 0.140, 0.008), mi=0)
    box(bm_t, (0.0, 0.0, 0.0075), (0.022, 0.052, 0.004), mi=2)
    sphere(bm_t, (0.0, 0.0, 0.013), 0.012, mi=0, seg=12)
    cyl(bm_t, (0.0, -0.004, 0.016), 0.0072, 0.044, seg=12, r2=0.0084, mi=4, rot=Matrix.Rotation(math.radians(-22.0), 3, "X"))
    sphere(bm_t, (0.0, -0.046, 0.0125), 0.0052, mi=3, seg=10)
    toggle = obj_from_bm(
        f"{name}_ToggleSwitch",
        bm_t,
        [M["antique_bronze"], M["inlaid_gold"], M["obsidian_lacquer"], M["power_jewel"], M["crimson_lacquer"]],
        bevel=0.0006,
        parent=ctrl_root,
    )
    toggle.location = (1.00, -1.07, z_deck)

    # Control 3: Pitch slider fader @ (1.365, -0.60) -> r = 1.491
    bm_p = bmesh.new()
    box(bm_p, (0.0, 0.0, 0.0), (0.088, 0.340, 0.0075), mi=0)
    box(bm_p, (0.008, 0.0, 0.0065), (0.016, 0.284, 0.0035), mi=2)
    for k in range(9):
        yy = -0.120 + 0.240 * k / 8.0
        box(bm_p, (-0.020, yy, 0.0075), (0.022 if k == 4 else 0.014, 0.0034, 0.0022), mi=1)
    yk = -0.018
    box(bm_p, (0.008, yk, 0.008), (0.028, 0.022, 0.014), mi=0)
    cyl(bm_p, (-0.030, yk, 0.028), 0.0135, 0.076, seg=18, mi=3, axis="X")
    cyl(bm_p, (0.006, yk, 0.028), 0.0142, 0.0040, seg=18, mi=1, axis="X")
    slider = obj_from_bm(
        f"{name}_PitchSlider",
        bm_p,
        [M["antique_bronze"], M["inlaid_gold"], M["obsidian_lacquer"], M["jade"]],
        bevel=0.0006,
        parent=ctrl_root,
    )
    slider.location = (1.365, -0.60, z_deck)

    return {
        "root": root,
        "feet": feet,
        "body": body,
        "fascia": fascia,
        "led_bars": led_bars,
        "controls": {"root": ctrl_root, "knob": knob, "toggle": toggle, "slider": slider},
    }


# ====================================================================== 2. Platter + Micro-Groove Vinyl + Optional Outer Stage Ring
def build_platter_assembly(
    M: dict,
    *,
    name: str = "TT_Platter",
    include_stage_ring: bool = True,
    n_sectors: int = 8,
    front_angle: float = -math.pi * 0.5,
    loc=(0.0, 0.0, 0.0),
    parent=None,
) -> dict:
    """Build heavy stepped bronze platter rim (72 strobe dots), anisotropic vinyl disc, and optional outer stage ring."""
    col = get_collection()
    root = bpy.data.objects.new(name, None)
    col.objects.link(root)
    if parent is not None:
        root.parent = parent
    root.location = tuple(loc)

    # 2A. Stepped platter rim (r = 1.000..1.045, z = -0.050..+0.002) + 72 strobe dots
    r_in, r_out, z_bot, z_top = 1.000, 1.045, -0.050, 0.002
    bm_rim = bmesh.new()
    prof = [
        (0.100, z_bot),
        (r_out - 0.012, z_bot),
        (r_out - 0.001, z_bot + 0.005),
        (r_out - 0.001, z_bot + 0.013),
        (r_out - 0.013, z_bot + 0.015),
        (r_out - 0.013, z_top - 0.013),
        (r_out, z_top - 0.011),
        (r_out, z_top - 0.004),
        (r_out - 0.006, z_top),
        (r_in + 0.004, z_top),
        (r_in, z_top - 0.004),
        (r_in, -0.020),
        (0.100, -0.020),
    ]
    mi_segs = [0, 0, 0, 1, 2, 2, 0, 1, 0, 0, 0, 2, 2]
    lathe_ring_closed(bm_rim, prof, seg=144, mi_per_seg=mi_segs)
    for k in range(72):
        a = 2.0 * math.pi * k / 72.0
        r_dot = r_out - 0.0095
        z_dot = (z_bot + 0.015 + z_top - 0.013) * 0.5
        is_maj = (k % 9 == 0)
        sphere(bm_rim, (r_dot * math.cos(a), r_dot * math.sin(a), z_dot), 0.0046 if is_maj else 0.0032, mi=1, seg=8)
    platter_rim = obj_from_bm(
        f"{name}_Rim", bm_rim, [M["brushed_bronze"], M["inlaid_gold"], M["dark_bronze_recess"]], smooth=True, parent=root
    )

    # 2B. Anisotropic micro-groove vinyl disc (r = 0..1.000, z = -0.020..0.000, top strictly Z0 = 0.000)
    bm_vn = bmesh.new()
    seg = 144
    z_vbot, z_vtop = -0.020, 0.000
    rings_def = [
        (0.16, z_vtop, 1),
        (0.320, z_vtop, 1),
        (0.322, z_vtop + 0.0004, 2),
        (0.340, z_vtop + 0.0004, 2),
        (0.344, z_vtop, 0),
        (0.975, z_vtop, 0),
        (0.996, z_vtop, 0),
        (1.000, z_vtop - 0.003, 0),
        (1.000, z_vbot + 0.002, 0),
        (0.996, z_vbot, 0),
    ]
    v_ct = bm_vn.verts.new((0.0, 0.0, z_vtop))
    v_cb = bm_vn.verts.new((0.0, 0.0, z_vbot))
    v_rings = []
    for r, z, _ in rings_def:
        v_rings.append([bm_vn.verts.new((r * math.cos(2.0 * math.pi * k / seg), r * math.sin(2.0 * math.pi * k / seg), z)) for k in range(seg)])
    for k in range(seg):
        kn = (k + 1) % seg
        f = bm_vn.faces.new((v_ct, v_rings[0][k], v_rings[0][kn]))
        f.material_index = rings_def[0][2]
    for ri in range(len(v_rings) - 1):
        ra, rb = v_rings[ri], v_rings[ri + 1]
        mi = rings_def[ri + 1][2]
        for k in range(seg):
            kn = (k + 1) % seg
            f = bm_vn.faces.new((ra[k], rb[k], rb[kn], ra[kn]))
            f.material_index = mi
    for k in range(seg):
        kn = (k + 1) % seg
        f = bm_vn.faces.new((v_cb, v_rings[-1][kn], v_rings[-1][k]))
        f.material_index = 0
    for k in range(12):
        a = front_angle + 2.0 * math.pi * k / 12.0
        radial_bar_polar(bm_vn, 0.326, 0.336, 0.0, 0.0042, z_vtop - 0.0001, z_vtop + 0.0006, a, mi=2)
    vinyl_disc = obj_from_bm(
        f"{name}_VinylDisc", bm_vn, [M["vinyl_grooves"], M["vinyl_label"], M["inlaid_gold"]], smooth=True, parent=root
    )

    stage_ring = None
    ring_dividers = None
    if include_stage_ring:
        sr_in, sr_out, sz_bot, sz_top = 0.970, 1.300, 0.004, 0.012
        bm_sr = bmesh.new()
        s_prof = [
            (sr_in + 0.002, sz_bot),
            (sr_in, sz_bot + 0.002),
            (sr_in, sz_top + 0.0008),
            (sr_in + 0.003, sz_top + 0.0016),
            (sr_in + 0.014, sz_top + 0.0016),
            (sr_in + 0.018, sz_top),
            (sr_out - 0.020, sz_top),
            (sr_out - 0.016, sz_top + 0.0018),
            (sr_out - 0.004, sz_top + 0.0018),
            (sr_out, sz_top + 0.0004),
            (sr_out, sz_bot + 0.0024),
            (sr_out - 0.005, sz_bot),
        ]
        lathe_ring_closed(bm_sr, s_prof, seg=144, mi_per_seg=[1, 1, 1, 1, 2, 0, 2, 1, 2, 1, 1, 3])
        stage_ring = obj_from_bm(
            f"{name}_StageRing",
            bm_sr,
            [M["matte_stage"], M["brushed_bronze"], M["inlaid_gold"], M["dark_bronze_recess"]],
            smooth=True,
            parent=root,
        )

        # Radial inlaid sector dividers aligned at front_angle + (pi / n_sectors) + k*(2pi / n_sectors)
        bm_div = bmesh.new()
        r0, r1 = sr_in + 0.021, sr_out - 0.023
        arc_strip(bm_div, r0, r0 + 0.0032, sz_top - 0.0004, sz_top + 0.0012, 0.0, 2.0 * math.pi, segs=128, mi=0)
        arc_strip(bm_div, r1 - 0.0032, r1, sz_top - 0.0004, sz_top + 0.0012, 0.0, 2.0 * math.pi, segs=128, mi=0)
        step_a = 2.0 * math.pi / float(n_sectors)
        for k in range(n_sectors):
            a = front_angle + step_a * 0.5 + k * step_a
            radial_bar_polar(bm_div, r0, r1, 0.0, 0.0056, sz_top - 0.0004, sz_top + 0.0016, a, mi=0)
            rm = (r0 + r1) * 0.5
            box(bm_div, (rm * math.cos(a), rm * math.sin(a), sz_top - 0.0004), (0.024, 0.024, 0.0022), rot=a + math.pi * 0.25, mi=0)
        ring_dividers = obj_from_bm(f"{name}_RingDividers", bm_div, [M["inlaid_gold"], M["brushed_bronze"]], bevel=0.0004, parent=stage_ring)

    return {
        "root": root,
        "platter_rim": platter_rim,
        "vinyl_disc": vinyl_disc,
        "stage_ring": stage_ring,
        "ring_dividers": ring_dividers,
    }


# ====================================================================== 3. Decoupled Gimbal Tonearm with Exact Stylus IK
def build_tonearm(
    M: dict,
    *,
    name: str = "TT_Tonearm",
    piv: Sequence[float] = DEFAULT_COORDS["arm_pivot"],
    head_r: float = DEFAULT_COORDS["arm_head_r"],
    head_deg: float = DEFAULT_COORDS["arm_head_deg"],
    z_stylus_world: float = 0.004,
    parent=None,
) -> dict:
    """Build a decoupled 2-axis gimbal tonearm (Z-yaw + Y-pitch) with exact stylus landing IK.

    Hierarchy:
      root @ piv
        ├── base (fixed plinth mount + cueing lift arc)
        ├── arm_rest (velvet-lined cradle at a_rest)
        └── yaw @ local (0, 0, +0.110)  [animate rotation_euler.z between a_rest and a_play]
              ├── post (gimbal outer ring)
              └── lift @ local (0, 0, 0) [animate rotation_euler.y between pitch_rest, pitch_hover, pitch_play]
                    ├── tube (S-curved tapered bronze arm tube)
                    ├── counterweight (knurled tracking-force dial)
                    ├── headshell (slotted bronze headshell + finger lift)
                    └── stylus (cantilever + sapphire tip solving exact landing at head_r, head_deg, z_stylus_world)
    """
    col = get_collection()
    piv_v = Vector(piv)
    head_rad = math.radians(head_deg)
    head_xy = Vector((math.cos(head_rad) * head_r, math.sin(head_rad) * head_r, 0.0))
    d_xy = head_xy - Vector((piv_v.x, piv_v.y, 0.0))
    arm_l = d_xy.length
    a_play = math.atan2(d_xy.y, d_xy.x)
    a_rest = -math.pi * 0.5 + 0.14  # Clears record edge while keeping headshell inside plinth X <= 1.50

    z_yaw = 0.110
    pitch_play = 0.058
    pitch_rest = 0.0
    pitch_hover = -0.024

    # Exact inverse kinematics for stylus tip in lift-local frame
    dz_target = z_stylus_world - (piv_v.z + z_yaw)
    p_tip_local = Matrix.Rotation(-pitch_play, 3, "Y") @ Vector((arm_l, 0.0, dz_target))

    mats = [
        M["antique_bronze"],
        M["brushed_bronze"],
        M["inlaid_gold"],
        M["obsidian_lacquer"],
        M["crimson_lacquer"],
        M["velvet"],
        M["jade"],
    ]

    def _empty(ename: str, loc=(0, 0, 0), p_obj=None):
        e = bpy.data.objects.new(ename, None)
        e.location = loc
        e.empty_display_size = 0.06
        col.objects.link(e)
        if p_obj is not None:
            e.parent = p_obj
        return e

    root = _empty(f"{name}_Root", loc=piv_v, p_obj=parent)

    # 3A. Fixed pedestal base + VTA collar + cueing lift arc
    bm_base = bmesh.new()
    cyl(bm_base, (0, 0, 0.0), 0.106, 0.012, seg=32, r2=0.102, mi=0)
    cyl(bm_base, (0, 0, 0.012), 0.100, 0.006, seg=32, r2=0.092, mi=2)
    for k in range(8):
        a = 2.0 * math.pi * k / 8.0 + math.pi / 8.0
        cyl(bm_base, (math.cos(a) * 0.095, math.sin(a) * 0.095, 0.012), 0.0048, 0.0055, seg=6, mi=2)
    cyl(bm_base, (0, 0, 0.018), 0.082, 0.024, seg=32, r2=0.074, mi=1)
    cyl(bm_base, (0, 0, 0.042), 0.077, 0.011, seg=36, r2=0.075, mi=3)
    cyl(bm_base, (0, 0, 0.053), 0.068, 0.018, seg=32, r2=0.066, mi=0)
    cyl(bm_base, (0, 0, 0.071), 0.062, 0.008, seg=28, r2=0.050, mi=2)
    cyl(bm_base, (0, 0, 0.079), 0.044, 0.009, seg=24, r2=0.038, mi=0)
    arc_pts = [
        (math.cos(a_play - 0.14 + 0.38 * k / 12.0) * 0.115, math.sin(a_play - 0.14 + 0.38 * k / 12.0) * 0.115, 0.084)
        for k in range(13)
    ]
    tube_sweep(bm_base, arc_pts, 0.0036, seg=8, mi=0)
    base_obj = obj_from_bm(f"{name}_Base", bm_base, mats, bevel=0.0008, parent=root)

    # 3B. Velvet-lined crescent rest cradle along a_rest
    bm_rest = bmesh.new()
    r_rest = 0.25
    rx, ry = math.cos(a_rest) * r_rest, math.sin(a_rest) * r_rest
    cyl(bm_rest, (rx, ry, 0.0), 0.026, 0.010, seg=18, r2=0.022, mi=0)
    cyl(bm_rest, (rx, ry, 0.010), 0.020, 0.008, seg=16, r2=0.012, mi=2)
    cyl(bm_rest, (rx, ry, 0.018), 0.0095, 0.072, seg=14, r2=0.0080, mi=1)
    perp_r = Vector((-math.sin(a_rest), math.cos(a_rest), 0.0))
    cradle_c = Vector((rx, ry, z_yaw - 0.002))
    fork_pts, vel_pts = [], []
    for k in range(13):
        af = -math.pi * 0.56 + math.pi * 1.12 * (k / 12.0)
        off_p = perp_r * (math.sin(af) * 0.0175) + Vector((0.0, 0.0, -math.cos(af) * 0.0145 + 0.002))
        fork_pts.append(cradle_c + off_p)
        vel_pts.append(cradle_c + off_p * 0.84 + Vector((0.0, 0.0, 0.0012)))
    tube_sweep(bm_rest, fork_pts, 0.0042, seg=8, mi=0)
    tube_sweep(bm_rest, vel_pts, 0.0026, seg=8, mi=5)
    arm_rest_obj = obj_from_bm(f"{name}_Rest", bm_rest, mats, bevel=0.0006, parent=root)

    # 3C. Yaw pivot + gimbal post
    yaw = _empty(f"{name}_Yaw", loc=(0.0, 0.0, z_yaw), p_obj=root)
    bm_post = bmesh.new()
    cyl(bm_post, (0, 0, -0.022), 0.024, 0.024, seg=20, r2=0.020, mi=1)
    for sy in (-0.042, 0.042):
        box(bm_post, (0.0, sy, -0.022), (0.022, 0.012, 0.044), mi=0)
        sphere(bm_post, (0.0, sy * 1.08, 0.0), 0.007, mi=2, seg=10)
    box(bm_post, (0.0, 0.0, 0.020), (0.022, 0.096, 0.010), mi=1)
    sphere(bm_post, (0.0, 0.0, 0.032), 0.009, mi=6, seg=12)
    post_obj = obj_from_bm(f"{name}_Post", bm_post, mats, bevel=0.0006, parent=yaw)

    # 3D. Lift pivot + S-curved tube + counterweight + headshell + exact IK stylus
    lift = _empty(f"{name}_Lift", loc=(0.0, 0.0, 0.0), p_obj=yaw)
    hs_ang = math.radians(-22.0)
    ca_h, sa_h = math.cos(hs_ang), math.sin(hs_ang)
    hs_origin = Vector((p_tip_local.x - 0.078 * ca_h, p_tip_local.y - 0.078 * sa_h, p_tip_local.z + 0.032))

    # S-curved tapered arm tube from counterweight tail (-0.23) through pivot (0) to headshell collar
    n_seg_t = 24
    tube_pts = []
    tube_rads = []
    for i in range(n_seg_t + 1):
        u = i / float(n_seg_t)
        x = u * hs_origin.x
        y = math.sin(u * math.pi) * (0.038 * (1.0 - 0.45 * u)) + u * hs_origin.y
        z = u * hs_origin.z + 0.008 * math.sin(u * math.pi)
        tube_pts.append(Vector((x, y, z)))
        tube_rads.append(0.0115 * (1.0 - 0.34 * u))
    bm_tube = bmesh.new()
    tube_sweep(bm_tube, [Vector((-0.24, 0.0, 0.0)), Vector((0.0, 0.0, 0.0))] + tube_pts, [0.0115, 0.0115] + tube_rads, seg=14, mi=1)
    # Decorative gold collars along arm tube
    for idx_c in (4, 10, 17):
        p_c = tube_pts[idx_c]
        p_n = tube_pts[min(n_seg_t, idx_c + 1)]
        tube_sweep(bm_tube, [p_c, p_c + (p_n - p_c).normalized() * 0.014], 0.0125 * (1.0 - 0.28 * idx_c / n_seg_t), seg=14, mi=2)
    tube_obj = obj_from_bm(f"{name}_Tube", bm_tube, mats, parent=lift)

    # Counterweight cylinder + tracking-force dial
    bm_cw = bmesh.new()
    cyl(bm_cw, (-0.22, 0.0, 0.0), 0.034, 0.088, seg=24, mi=0, axis="X")
    cyl(bm_cw, (-0.132, 0.0, 0.0), 0.036, 0.012, seg=24, mi=2, axis="X")
    cyl(bm_cw, (-0.226, 0.0, 0.0), 0.028, 0.008, seg=24, mi=4, axis="X")
    cw_obj = obj_from_bm(f"{name}_Counterweight", bm_cw, mats, bevel=0.0007, parent=lift)

    # Headshell + finger lift + cartridge body
    def hs_pt(lx: float, ly: float, lz: float) -> Vector:
        return hs_origin + Vector((lx * ca_h - ly * sa_h, lx * sa_h + ly * ca_h, lz))

    bm_hs = bmesh.new()
    tube_sweep(bm_hs, [hs_pt(-0.012, 0, 0), hs_pt(0.014, 0, 0)], [0.0115, 0.0105], seg=12, mi=2)
    for lx, ly, lz, sx, sy, sz, mi in (
        (0.056, 0.0, 0.002, 0.088, 0.014, 0.0065, 0),
        (0.056, -0.017, 0.001, 0.082, 0.007, 0.0060, 0),
        (0.056, 0.017, 0.001, 0.082, 0.007, 0.0060, 0),
        (0.018, 0.0, 0.001, 0.014, 0.044, 0.0068, 0),
        (0.095, 0.0, 0.001, 0.014, 0.040, 0.0065, 0),
        (0.056, 0.0, 0.0085, 0.082, 0.0055, 0.0038, 2),
        (0.062, 0.0, -0.013, 0.058, 0.030, 0.014, 3),
        (0.066, 0.0, -0.018, 0.050, 0.026, 0.006, 2),
    ):
        p_b = hs_pt(lx, ly, lz)
        box(bm_hs, (p_b.x, p_b.y, p_b.z), (sx, sy, sz), rot=hs_ang, mi=mi)
    fl_pts = [hs_pt(0.078, -0.018, 0.004), hs_pt(0.088, -0.042, 0.009), hs_pt(0.104, -0.058, 0.022)]
    tube_sweep(bm_hs, fl_pts, [0.0028, 0.0022, 0.0018], seg=8, mi=2)
    sphere(bm_hs, fl_pts[-1], 0.0034, mi=6, seg=8)
    headshell_obj = obj_from_bm(f"{name}_Headshell", bm_hs, mats, bevel=0.0004, parent=lift)

    # Cantilever + sapphire stylus tip strictly landing on p_tip_local
    bm_st = bmesh.new()
    tube_sweep(bm_st, [hs_pt(0.068, 0.0, -0.016), p_tip_local + Vector((0.0, 0.0, 0.0036))], [0.0022, 0.0011], seg=8, mi=2)
    cyl(bm_st, (p_tip_local.x, p_tip_local.y, p_tip_local.z + 0.0032), 0.0022, 0.0024, seg=8, mi=2)
    cyl(bm_st, (p_tip_local.x, p_tip_local.y, p_tip_local.z), 0.00025, 0.0034, seg=8, r2=0.0019, mi=6)
    stylus_obj = obj_from_bm(f"{name}_Stylus", bm_st, mats, parent=lift)

    # Default pose: resting cleanly in playing position (animate yaw/lift for drop ritual)
    yaw.rotation_euler = (0.0, 0.0, a_play)
    lift.rotation_euler = (0.0, pitch_play, 0.0)

    return {
        "root": root,
        "base": base_obj,
        "arm_rest": arm_rest_obj,
        "yaw": yaw,
        "post": post_obj,
        "lift": lift,
        "tube": tube_obj,
        "counterweight": cw_obj,
        "headshell": headshell_obj,
        "stylus": stylus_obj,
        "a_play": a_play,
        "a_rest": a_rest,
        "pitch_play": pitch_play,
        "pitch_rest": pitch_rest,
        "pitch_hover": pitch_hover,
        "arm_length": arm_l,
    }


# ====================================================================== 4. Convenience Full-Turntable Assembler
def build_turntable(
    *,
    name: str = "Turntable",
    plaque_text: str = "VINYL STAGE",
    watermark_text: str = "STUDIO",
    font_path: str | Path | None = None,
    include_stage_ring: bool = True,
    include_desk: bool = True,
    n_vu_bars: int = 16,
    material_overrides: dict | None = None,
) -> dict:
    """Build the complete turntable assembly (plinth + platter + tonearm + optional matte desk)."""
    M = build_hardware_materials(prefix=f"{name}_", **(material_overrides or {}))
    plinth = build_plinth(
        M,
        name=f"{name}_Plinth",
        plaque_text=plaque_text,
        watermark_text=watermark_text,
        font_path=font_path,
        n_vu_bars=n_vu_bars,
    )
    platter = build_platter_assembly(
        M,
        name=f"{name}_Platter",
        include_stage_ring=include_stage_ring,
    )
    arm = build_tonearm(M, name=f"{name}_Arm")

    desk = None
    if include_desk:
        bm_d = bmesh.new()
        box(bm_d, (0.0, 0.0, DEFAULT_COORDS["z_floor"] - 0.12), (16.0, 12.0, 0.12), mi=0)
        m_desk = proc_pbr(
            f"{name}_DeskWalnut", (0.014, 0.011, 0.012),
            rough=0.48, metal=0.0, noise=0.14, nscale=16.0, bump=0.08,
            coat=0.18, coat_rough=0.28, ao_dist=0.12, ao_amt=0.65, edge_wear=0.0, shader_bevel=0.0,
        )
        desk = obj_from_bm(f"{name}_Desk", bm_d, [m_desk])

    return {
        "materials": M,
        "plinth": plinth,
        "platter": platter,
        "arm": arm,
        "desk": desk,
    }
