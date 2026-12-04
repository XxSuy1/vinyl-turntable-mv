#!/usr/bin/env python3
"""Eight 100% procedural sculptural vinyl turntable assets for the v3.0 Modular 3-Layer Library.

Zero external textures, zero external fonts, zero real-person portraits, zero copyrighted IP.
Every turntable strictly honors the shared spatial contract (`1 BU = 1.0 m`, Z-up):
  - Footprint:   |X| <= 0.26 m, |Y| <= 0.22 m, chassis rests cleanly at Z = 0.0
  - Vinyl deck:  12-inch platter top at Z = +0.098 m, radius R = 0.150 m
  - Tonearm:     articulated gimbal arm tracking outer groove (R ~ 0.136 m)
  - Nameplate:   anti-washout dark beveled plaque with crisp ASCII embossing

Themes (`TURNTABLE_CATALOG`):
  1. orbital_engine       — Sci-Fi 7-Buttress Planetary Engine Deck
  2. brass_orrery         — Steampunk Brass Star-Rail Orrery Deck
  3. cryo_chess           — Tactical Cryo Chessboard Deck w/ Frost Tubes & -196C Dial
  4. tramway_1987         — Retro 1987 Brass-Gate Tramway Deck
  5. clockwork_reliquary  — Gothic Brass Clockwork & Vacuum-Tube Deck
  6. porcelain_pavilion   — Blue-and-White Porcelain & Jade Scroll Deck
  7. grand_opera          — Crimson Velvet & Gold Arch Opera Deck
  8. cathedral_organ      — Golden Pipe-Organ & Kintsugi Vinyl Deck

Usage:
    blender -b --python turntable_pack.py -- \
      --theme orbital_engine --style pbr --out ./orbital_engine.blend --render ./preview.png
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path
from typing import Dict, Optional, Sequence, Tuple

import bpy

_THIS_DIR = Path(__file__).resolve().parent
if str(_THIS_DIR) not in sys.path:
    sys.path.insert(0, str(_THIS_DIR))

from stylized_kit import (  # noqa: E402
    VINYL_RADIUS,
    VINYL_TOP_Z,
    add_beveled_box,
    add_beveled_cyl,
    add_torus_ring,
    add_tube_path,
    add_uv_sphere,
    clear_scene,
    ensure_collection,
    make_anti_washout_plaque,
    make_pbr_mat,
    make_style_mat,
    make_vinyl_mat,
    setup_3layer_lighting,
    setup_locked_camera,
    setup_render,
)

TURNTABLE_CATALOG: Dict[str, Dict[str, object]] = {
    "orbital_engine": {
        "name": "Orbital Engine Deck",
        "label_top": "ORBITAL DECK 01",
        "label_bottom": "LP 33",
        "mood": "cyber_cold",
        "default_style": "pbr",
        "accent_rgb": (0.24, 0.84, 1.00),
        "summary": "Heavy dark-titanium 7-buttress planetary thruster deck with glowing cyan vents & gantry tonearm.",
    },
    "brass_orrery": {
        "name": "Brass Orrery Deck",
        "label_top": "STAR RAIL 33",
        "label_bottom": "ORRERY",
        "mood": "warm_gold",
        "default_style": "arcane",
        "accent_rgb": (0.96, 0.74, 0.34),
        "summary": "Antique brass & mahogany steampunk deck crowned by 3 concentric tilted celestial orrery rings.",
    },
    "cryo_chess": {
        "name": "Cryo Chessboard Deck",
        "label_top": "CRYO GAMBIT",
        "label_bottom": "-196C",
        "mood": "cyber_cold",
        "default_style": "arcane",
        "accent_rgb": (0.34, 0.88, 1.00),
        "summary": "Frosted gunmetal tactical chessboard plinth with twin cryo coolant tubes & -196C pressure dial.",
    },
    "tramway_1987": {
        "name": "1987 Brass-Gate Tramway Deck",
        "label_top": "TRAMWAY 1987",
        "label_bottom": "LP 33",
        "mood": "warm_gold",
        "default_style": "arcane",
        "accent_rgb": (0.96, 0.78, 0.36),
        "summary": "Emerald-and-cream retro tram deck featuring diamond brass scissor-gate lattice, twin lamps & bell.",
    },
    "clockwork_reliquary": {
        "name": "Clockwork Reliquary Deck",
        "label_top": "CLOCKWORK",
        "label_bottom": "LP 33",
        "mood": "crimson_noir",
        "default_style": "arcane",
        "accent_rgb": (0.98, 0.62, 0.24),
        "summary": "Gothic dark-bronze plinth with 4 caged glowing amber vacuum tubes & interlocking brass escapement gears.",
    },
    "porcelain_pavilion": {
        "name": "Porcelain Pavilion Deck",
        "label_top": "PORCELAIN",
        "label_bottom": "LP 33",
        "mood": "jade_dawn",
        "default_style": "arcane",
        "accent_rgb": (0.38, 0.76, 0.94),
        "summary": "Glazed blue-and-white porcelain octagonal plinth with upturned pavilion eaves & celadon jade scroll rollers.",
    },
    "grand_opera": {
        "name": "Grand Opera Deck",
        "label_top": "GRAND OPERA",
        "label_bottom": "LP 33",
        "mood": "crimson_noir",
        "default_style": "arcane",
        "accent_rgb": (0.98, 0.74, 0.32),
        "summary": "Crimson velvet & gilded proscenium-arch opera deck lined with warm brass footlight globes.",
    },
    "cathedral_organ": {
        "name": "Cathedral Pipe-Organ Deck",
        "label_top": "PIPE ORGAN",
        "label_bottom": "LP 33",
        "mood": "warm_gold",
        "default_style": "arcane",
        "accent_rgb": (0.98, 0.78, 0.34),
        "summary": "Hammered-gold ranked pipe-organ console with gothic trefoil frieze & molten kintsugi gold-veined vinyl.",
    },
}


# ---------------------------------------------------------------------------
# Shared Precision Hardware Sub-Assemblies (Platter, Label, Tonearm, Feet)
# ---------------------------------------------------------------------------

def _build_vinyl_platter(
    col: bpy.types.Collection,
    prefix: str,
    style: str,
    rim_mat: bpy.types.Material,
    label_primary: Sequence[float],
    label_accent: Sequence[float],
    vinyl_tint: Sequence[float] = (0.015, 0.018, 0.024),
    kintsugi_rgb: Optional[Sequence[float]] = None,
    glow_ring_rgb: Optional[Sequence[float]] = None,
) -> bpy.types.Object:
    """Build exact R=0.150 m vinyl platter with top surface at Z=+0.098 m + strobe rim & Art Deco label."""
    platter_root = bpy.data.objects.new(f"{prefix}_Platter_Pivot", None)
    platter_root.empty_display_type = "PLAIN_AXES"
    platter_root.empty_display_size = 0.02
    platter_root.location = (0.0, 0.0, VINYL_TOP_Z)
    col.objects.link(platter_root)

    # Heavy machined sub-platter rim (sits below vinyl disc)
    sub_platter = add_beveled_cyl(
        f"{prefix}_SubPlatter",
        loc=(0.0, 0.0, -0.011),
        radius=VINYL_RADIUS + 0.005,
        depth=0.016,
        vertices=64,
        bevel_width=0.0018,
        bevel_segments=2,
        mat=rim_mat,
        col=col,
    )
    sub_platter.parent = platter_root

    # Subtle glowing under-platter collar if themed
    if glow_ring_rgb is not None:
        m_glow = make_pbr_mat(
            f"{prefix}_PlatterGlow",
            base_color=glow_ring_rgb,
            roughness=0.25,
            emission=glow_ring_rgb,
            emission_strength=2.2,
            ao_darken=0.0,
        )
        ring = add_torus_ring(
            f"{prefix}_GlowCollar",
            loc=(0.0, 0.0, -0.015),
            major_radius=VINYL_RADIUS + 0.006,
            minor_radius=0.0022,
            major_seg=64,
            minor_seg=10,
            mat=m_glow,
            col=col,
        )
        ring.parent = platter_root

    # Strobe dots around platter rim (24 precision metallic bevel pips)
    m_dot = make_pbr_mat(f"{prefix}_StrobeDot", label_accent, metallic=0.92, roughness=0.18, ao_darken=0.0)
    for k in range(24):
        ang = 2.0 * math.pi * k / 24.0
        rr = VINYL_RADIUS + 0.0052
        dot = add_beveled_cyl(
            f"{prefix}_Strobe_{k:02d}",
            loc=(rr * math.cos(ang), rr * math.sin(ang), -0.009),
            radius=0.0020,
            depth=0.0032,
            rot_euler=(math.pi * 0.5, 0.0, ang + math.pi * 0.5),
            vertices=8,
            bevel_width=0.0003,
            bevel_segments=1,
            mat=m_dot,
            col=col,
        )
        dot.parent = platter_root

    # 12-inch vinyl record disc (exact top at local z=0.0 -> world Z=+0.098 m)
    m_vinyl = make_vinyl_mat(
        f"{prefix}_VinylMat",
        tint_rgb=vinyl_tint,
        kintsugi_rgb=kintsugi_rgb,
        groove_ring_rgb=glow_ring_rgb,
    )
    disc = add_beveled_cyl(
        f"{prefix}_VinylDisc",
        loc=(0.0, 0.0, -0.0020),
        radius=VINYL_RADIUS,
        depth=0.0040,
        vertices=72,
        bevel_width=0.0008,
        bevel_segments=2,
        mat=m_vinyl,
        col=col,
    )
    disc.parent = platter_root

    # Geometric procedural center label (R=0.050 m, zero portraits)
    m_lbl_a = make_style_mat(f"{prefix}_LabelBase", label_primary, style=style, roughness=0.48)
    m_lbl_b = make_pbr_mat(
        f"{prefix}_LabelTrim",
        base_color=label_accent,
        metallic=0.85,
        roughness=0.22,
        emission=label_accent,
        emission_strength=0.22,
        ao_darken=0.0,
    )
    lbl = add_beveled_cyl(
        f"{prefix}_CenterLabel",
        loc=(0.0, 0.0, 0.0002),
        radius=0.049,
        depth=0.0008,
        vertices=48,
        bevel_width=0.0002,
        bevel_segments=1,
        mat=m_lbl_a,
        col=col,
    )
    lbl.parent = platter_root

    for idx, r_ring in enumerate((0.046, 0.032, 0.017)):
        tr = add_torus_ring(
            f"{prefix}_LabelRing_{idx}",
            loc=(0.0, 0.0, 0.0007),
            major_radius=r_ring,
            minor_radius=0.00085,
            major_seg=48,
            minor_seg=8,
            mat=m_lbl_b,
            col=col,
        )
        tr.parent = platter_root

    # Precision metallic center spindle
    spindle = add_beveled_cyl(
        f"{prefix}_Spindle",
        loc=(0.0, 0.0, 0.0055),
        radius=0.0042,
        radius2=0.0030,
        depth=0.012,
        vertices=20,
        bevel_width=0.0008,
        bevel_segments=2,
        mat=m_lbl_b,
        col=col,
    )
    spindle.parent = platter_root
    return platter_root


def _build_tonearm(
    col: bpy.types.Collection,
    prefix: str,
    metal_mat: bpy.types.Material,
    accent_mat: bpy.types.Material,
    base_xy: Tuple[float, float] = (0.198, 0.132),
    deck_z: float = 0.078,
    curved: bool = True,
) -> bpy.types.Object:
    """Build articulated gimbal tonearm resting cleanly over outer vinyl groove (R ~ 0.136 m)."""
    bx, by = base_xy
    arm_root = bpy.data.objects.new(f"{prefix}_Tonearm_Pivot", None)
    arm_root.empty_display_type = "PLAIN_AXES"
    arm_root.empty_display_size = 0.015
    arm_root.location = (bx, by, deck_z)
    col.objects.link(arm_root)

    # Stepped circular gimbal base + vertical tower + yoke
    b1 = add_beveled_cyl(f"{prefix}_ArmBase", (0.0, 0.0, 0.007), 0.028, 0.014, vertices=32, bevel_width=0.002, mat=metal_mat, col=col)
    b2 = add_beveled_cyl(f"{prefix}_ArmRing", (0.0, 0.0, 0.016), 0.022, 0.006, vertices=32, bevel_width=0.001, mat=accent_mat, col=col)
    tower = add_beveled_cyl(f"{prefix}_ArmTower", (0.0, 0.0, 0.032), 0.009, 0.028, vertices=24, bevel_width=0.0012, mat=metal_mat, col=col)
    gimbal = add_beveled_box(f"{prefix}_ArmGimbal", (0.0, 0.0, 0.044), (0.024, 0.020, 0.018), bevel_width=0.0025, mat=accent_mat, col=col)
    for part in (b1, b2, tower, gimbal):
        part.parent = arm_root

    # Target stylus point on outer vinyl groove (world (0.128, -0.046, VINYL_TOP_Z + 0.006))
    tx, ty = 0.128 - bx, -0.046 - by
    tz = (VINYL_TOP_Z + 0.014) - deck_z
    z_arm = 0.044

    # Counterweight extending rear-right
    back_vec = (-tx * 0.24, -ty * 0.24, 0.0)
    cw = add_beveled_cyl(
        f"{prefix}_Counterweight",
        loc=(back_vec[0], back_vec[1], z_arm),
        radius=0.012,
        depth=0.020,
        rot_euler=(math.pi * 0.5, 0.0, math.atan2(ty, tx) - math.pi * 0.5),
        vertices=24,
        bevel_width=0.002,
        mat=metal_mat,
        col=col,
    )
    cw.parent = arm_root

    if curved:
        pts = [
            (back_vec[0] * 1.15, back_vec[1] * 1.15, z_arm),
            (0.0, 0.0, z_arm),
            (tx * 0.38 + 0.014, ty * 0.38, z_arm - 0.002),
            (tx * 0.74 + 0.010, ty * 0.74, (z_arm + tz) * 0.52),
            (tx, ty, tz),
        ]
    else:
        pts = [
            (back_vec[0] * 1.15, back_vec[1] * 1.15, z_arm),
            (0.0, 0.0, z_arm),
            (tx * 0.5, ty * 0.5, (z_arm + tz) * 0.55),
            (tx, ty, tz),
        ]
    wand = add_tube_path(f"{prefix}_ArmWand", pts, radius=0.0032, bevel_resolution=6, mat=accent_mat, col=col)
    wand.parent = arm_root

    # Headshell & cartridge poised cleanly above outer groove
    ang_head = math.atan2(ty, tx) + math.pi * 0.55
    head = add_beveled_box(
        f"{prefix}_Headshell",
        loc=(tx, ty, tz - 0.003),
        size=(0.014, 0.028, 0.009),
        rot_euler=(0.08, 0.0, ang_head),
        bevel_width=0.0018,
        mat=metal_mat,
        col=col,
    )
    stylus = add_beveled_cyl(
        f"{prefix}_Stylus",
        loc=(tx - 0.002, ty - 0.002, (VINYL_TOP_Z + 0.004) - deck_z),
        radius=0.0022,
        radius2=0.0005,
        depth=0.008,
        vertices=12,
        bevel_width=0.0002,
        mat=accent_mat,
        col=col,
    )
    head.parent = arm_root
    stylus.parent = arm_root
    return arm_root


def _add_corner_feet(
    col: bpy.types.Collection,
    prefix: str,
    mat: bpy.types.Material,
    dx: float = 0.205,
    dy: float = 0.165,
    radius: float = 0.022,
    height: float = 0.014,
) -> None:
    """Four isolation feet resting cleanly on Z=0.0."""
    for idx, (sx, sy) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
        add_beveled_cyl(
            f"{prefix}_Foot_{idx}",
            loc=(sx * dx, sy * dy, height * 0.5),
            radius=radius,
            radius2=radius * 0.85,
            depth=height,
            vertices=24,
            bevel_width=0.002,
            mat=mat,
            col=col,
        )


def _add_control_knobs(
    col: bpy.types.Collection,
    prefix: str,
    body_mat: bpy.types.Material,
    accent_mat: bpy.types.Material,
    deck_z: float,
    positions: Sequence[Tuple[float, float]] = ((-0.205, -0.145), (-0.168, -0.160)),
) -> None:
    for idx, (kx, ky) in enumerate(positions):
        add_beveled_cyl(f"{prefix}_KnobBase_{idx}", (kx, ky, deck_z + 0.004), 0.015, 0.008, vertices=24, bevel_width=0.0015, mat=accent_mat, col=col)
        add_beveled_cyl(f"{prefix}_KnobCap_{idx}", (kx, ky, deck_z + 0.014), 0.0115, 0.014, vertices=24, bevel_width=0.0018, mat=body_mat, col=col)


# ---------------------------------------------------------------------------
# The 8 Iconic Procedural Sculptural Turntable Builders
# ---------------------------------------------------------------------------

def _build_orbital_engine(col: bpy.types.Collection, style: str) -> None:
    p = "TT_Orbital"
    m_armor = make_style_mat(f"{p}_Armor", (0.14, 0.16, 0.20), style=style, metallic=0.82, roughness=0.34)
    m_dark = make_style_mat(f"{p}_DarkSteel", (0.05, 0.06, 0.08), style=style, metallic=0.88, roughness=0.40)
    m_trim = make_style_mat(f"{p}_SteelTrim", (0.48, 0.54, 0.60), style=style, metallic=0.92, roughness=0.22)
    m_cyan = make_pbr_mat(f"{p}_PlasmaCyan", (0.18, 0.86, 1.00), roughness=0.20, emission=(0.18, 0.86, 1.00), emission_strength=3.6, ao_darken=0.0)
    m_warn = make_style_mat(f"{p}_WarnAmber", (0.92, 0.56, 0.10), style=style, roughness=0.38, emission=(0.95, 0.55, 0.10), emission_strength=0.45)

    # Heavy octagonal industrial reactor plinth (strictly within |X|<=0.25, |Y|<=0.21, Z>=0.0)
    add_beveled_cyl(f"{p}_BaseOct", (0.0, 0.0, 0.024), 0.205, 0.032, rot_euler=(0, 0, math.pi / 8.0), vertices=8, bevel_width=0.005, mat=m_dark, col=col, shade_smooth=False)
    add_beveled_cyl(f"{p}_UpperOct", (0.0, 0.0, 0.058), 0.192, 0.042, rot_euler=(0, 0, math.pi / 8.0), vertices=8, bevel_width=0.005, mat=m_armor, col=col, shade_smooth=False)
    add_beveled_box(f"{p}_FrontApron", (0.0, -0.158, 0.040), (0.29, 0.068, 0.064), bevel_width=0.005, mat=m_armor, col=col)

    # 7 symmetric angled armored buttress legs leaving front -90° doorway open for plaque!
    buttress_angles_deg = (90.0, 46.0, 134.0, 4.0, 176.0, -38.0, -142.0)
    for i, deg in enumerate(buttress_angles_deg):
        ang = math.radians(deg)
        rx, ry = math.cos(ang), math.sin(ang)
        leg_x = rx * 0.192
        leg_y = ry * 0.168
        add_beveled_box(
            f"{p}_Buttress_{i}",
            loc=(leg_x, leg_y, 0.048),
            size=(0.056, 0.026, 0.072),
            rot_euler=(0.0, 0.28, ang),
            bevel_width=0.0035,
            mat=m_armor,
            col=col,
        )
        add_beveled_box(
            f"{p}_FootPad_{i}",
            loc=(rx * 0.214, ry * 0.184, 0.009),
            size=(0.038, 0.032, 0.018),
            rot_euler=(0.0, 0.0, ang),
            bevel_width=0.0025,
            mat=m_dark,
            col=col,
        )
        # Glowing plasma cooling slit between buttresses
        add_beveled_box(
            f"{p}_CoolingSlit_{i}",
            loc=(rx * 0.178, ry * 0.158, 0.058),
            size=(0.011, 0.020, 0.028),
            rot_euler=(0.0, 0.0, ang),
            bevel_width=0.001,
            mat=m_cyan,
            col=col,
        )

    # Twin rear plasma cooling intake towers & exhaust vector fins
    for sx in (-1.0, 1.0):
        add_beveled_box(f"{p}_Tower_{int(sx)}", (sx * 0.175, 0.145, 0.105), (0.052, 0.052, 0.095), bevel_width=0.004, mat=m_armor, col=col)
        add_beveled_cyl(f"{p}_VentRing_{int(sx)}", (sx * 0.175, 0.145, 0.156), 0.020, 0.010, vertices=16, bevel_width=0.0015, mat=m_cyan, col=col)
        add_beveled_box(f"{p}_WarnStripe_{int(sx)}", (sx * 0.175, 0.117, 0.092), (0.040, 0.006, 0.012), bevel_width=0.001, mat=m_warn, col=col)

    # Rear-center miniature telemetry bridge
    add_beveled_box(f"{p}_TelemetryBridge", (0.0, 0.182, 0.102), (0.165, 0.032, 0.052), bevel_width=0.004, mat=m_dark, col=col)
    add_beveled_box(f"{p}_BridgeVisor", (0.0, 0.164, 0.110), (0.120, 0.006, 0.014), bevel_width=0.001, mat=m_cyan, col=col)

    _add_control_knobs(col, p, m_trim, m_dark, deck_z=0.078, positions=((-0.195, -0.140), (-0.158, -0.158)))
    _build_vinyl_platter(
        col, p, style, m_trim,
        label_primary=(0.06, 0.12, 0.18),
        label_accent=(0.24, 0.84, 1.00),
        vinyl_tint=(0.012, 0.018, 0.028),
        glow_ring_rgb=(0.18, 0.86, 1.00),
    )
    _build_tonearm(col, p, m_dark, m_trim, base_xy=(0.196, 0.115), deck_z=0.078, curved=False)


def _build_brass_orrery(col: bpy.types.Collection, style: str) -> None:
    p = "TT_Orrery"
    m_wood = make_style_mat(f"{p}_Walnut", (0.20, 0.09, 0.04), style=style, roughness=0.38, coat=0.28)
    m_brass = make_style_mat(f"{p}_Brass", (0.76, 0.56, 0.22), style=style, metallic=0.90, roughness=0.26)
    m_copper = make_style_mat(f"{p}_Copper", (0.64, 0.30, 0.16), style=style, metallic=0.86, roughness=0.32)
    m_dark = make_style_mat(f"{p}_AgedBronze", (0.16, 0.11, 0.07), style=style, metallic=0.72, roughness=0.44)
    m_sun = make_pbr_mat(f"{p}_SunGlow", (1.00, 0.78, 0.30), roughness=0.18, emission=(1.00, 0.74, 0.26), emission_strength=4.2, ao_darken=0.0)
    m_orb = make_pbr_mat(f"{p}_CyanOrb", (0.34, 0.80, 0.96), roughness=0.22, emission=(0.30, 0.76, 0.96), emission_strength=2.2, ao_darken=0.0)

    _add_corner_feet(col, p, m_brass, dx=0.205, dy=0.162, radius=0.024, height=0.016)
    # Stepped mahogany-and-brass steampunk chassis
    add_beveled_box(f"{p}_LowerPlinth", (0.0, 0.0, 0.032), (0.46, 0.37, 0.036), bevel_width=0.007, mat=m_wood, col=col)
    add_beveled_box(f"{p}_BrassBelt", (0.0, 0.0, 0.054), (0.472, 0.382, 0.012), bevel_width=0.003, mat=m_brass, col=col)
    add_beveled_box(f"{p}_UpperDeck", (0.0, 0.0, 0.070), (0.445, 0.355, 0.024), bevel_width=0.005, mat=m_wood, col=col)

    # Riveted corner brass clasps
    for idx, (sx, sy) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
        add_beveled_box(f"{p}_Clasp_{idx}", (sx * 0.222, sy * 0.175, 0.056), (0.034, 0.034, 0.056), bevel_width=0.004, mat=m_brass, col=col)

    # Exposed steampunk drive gear wheel on left flank
    add_beveled_cyl(f"{p}_GearHub", (-0.195, 0.025, 0.088), 0.036, 0.010, vertices=24, bevel_width=0.0015, mat=m_brass, col=col)
    for k in range(12):
        ang = 2.0 * math.pi * k / 12.0
        add_beveled_box(
            f"{p}_GearTooth_{k}",
            loc=(-0.195 + 0.038 * math.cos(ang), 0.025 + 0.038 * math.sin(ang), 0.088),
            size=(0.012, 0.008, 0.009),
            rot_euler=(0.0, 0.0, ang),
            bevel_width=0.001,
            mat=m_copper,
            col=col,
        )

    # Signature 3 concentric tilted celestial brass orrery rings rising behind platter (capped Z <= 0.235 m)
    orr_c = (-0.015, 0.165, 0.155)
    add_beveled_cyl(f"{p}_OrreryPillar", (orr_c[0], orr_c[1], 0.100), 0.014, 0.048, vertices=20, bevel_width=0.002, mat=m_dark, col=col)
    add_torus_ring(f"{p}_OrrRing_Outer", orr_c, 0.074, 0.0042, rot_euler=(math.radians(74), math.radians(12), math.radians(8)), mat=m_brass, col=col)
    add_torus_ring(f"{p}_OrrRing_Mid", orr_c, 0.055, 0.0036, rot_euler=(math.radians(58), math.radians(-26), math.radians(-14)), mat=m_copper, col=col)
    add_torus_ring(f"{p}_OrrRing_Inner", orr_c, 0.036, 0.0030, rot_euler=(math.radians(82), math.radians(32), math.radians(22)), mat=m_brass, col=col)
    add_uv_sphere(f"{p}_OrrSun", orr_c, radius=0.016, mat=m_sun, col=col)
    add_uv_sphere(f"{p}_OrrPlanetA", (orr_c[0] + 0.054, orr_c[1] - 0.012, orr_c[2] + 0.022), radius=0.0085, mat=m_orb, col=col)
    add_uv_sphere(f"{p}_OrrPlanetB", (orr_c[0] - 0.068, orr_c[1] + 0.005, orr_c[2] - 0.018), radius=0.0070, mat=m_brass, col=col)

    _add_control_knobs(col, p, m_brass, m_copper, deck_z=0.082, positions=((-0.192, -0.132), (-0.154, -0.146)))
    _build_vinyl_platter(
        col, p, style, m_brass,
        label_primary=(0.08, 0.12, 0.24),
        label_accent=(0.96, 0.74, 0.34),
        vinyl_tint=(0.014, 0.022, 0.048),
        glow_ring_rgb=(0.96, 0.72, 0.28),
    )
    _build_tonearm(col, p, m_dark, m_brass, base_xy=(0.194, 0.126), deck_z=0.082, curved=True)


def _build_cryo_chess(col: bpy.types.Collection, style: str) -> None:
    p = "TT_Cryo"
    m_gun = make_style_mat(f"{p}_Gunmetal", (0.10, 0.13, 0.18), style=style, metallic=0.84, roughness=0.30)
    m_frost = make_style_mat(f"{p}_FrostTile", (0.68, 0.78, 0.88), style=style, metallic=0.35, roughness=0.28, coat=0.45)
    m_obs = make_style_mat(f"{p}_ObsTile", (0.04, 0.06, 0.10), style=style, metallic=0.45, roughness=0.22, coat=0.40)
    m_chrome = make_style_mat(f"{p}_Chrome", (0.78, 0.84, 0.90), style=style, metallic=0.95, roughness=0.14)
    m_cryo = make_pbr_mat(f"{p}_CryoGlow", (0.20, 0.86, 1.00), roughness=0.12, emission=(0.18, 0.84, 1.00), emission_strength=3.8, ao_darken=0.0)
    m_crimson = make_pbr_mat(f"{p}_NeedleRed", (1.00, 0.18, 0.30), roughness=0.20, emission=(1.00, 0.16, 0.28), emission_strength=2.8, ao_darken=0.0)

    _add_corner_feet(col, p, m_chrome, dx=0.210, dy=0.165, radius=0.020, height=0.014)
    # Chamfered tactical chassis
    add_beveled_box(f"{p}_ChassisBase", (0.0, 0.0, 0.036), (0.47, 0.38, 0.048), bevel_width=0.008, mat=m_gun, col=col)
    add_beveled_box(f"{p}_UpperDeck", (0.0, 0.0, 0.068), (0.44, 0.35, 0.024), bevel_width=0.005, mat=m_obs, col=col)

    # Mini beveled chessboard tile strip along left & right front deck aprons
    for ix in range(4):
        for iy in range(2):
            m_sq = m_frost if (ix + iy) % 2 == 0 else m_obs
            add_beveled_box(
                f"{p}_ChessL_{ix}_{iy}",
                loc=(-0.206 + iy * 0.020, -0.105 + ix * 0.022, 0.0815),
                size=(0.018, 0.020, 0.004),
                bevel_width=0.001,
                mat=m_sq,
                col=col,
            )

    # Twin luminous cryo-coolant manifold tubes wrapping left & right flanks
    for sx in (-1.0, 1.0):
        pts = [
            (sx * 0.222, -0.125, 0.046),
            (sx * 0.244, -0.090, 0.056),
            (sx * 0.244, 0.095, 0.056),
            (sx * 0.215, 0.145, 0.072),
        ]
        add_tube_path(f"{p}_CryoTube_{int(sx)}", pts, radius=0.0085, bevel_resolution=8, mat=m_cryo, col=col)
        for yc in (-0.075, 0.0, 0.075):
            add_torus_ring(
                f"{p}_Clamp_{int(sx)}_{int(yc*100)}",
                loc=(sx * 0.244, yc, 0.056),
                major_radius=0.011,
                minor_radius=0.0028,
                rot_euler=(math.pi * 0.5, 0.0, 0.0),
                mat=m_chrome,
                col=col,
            )

    # Circular -196C cryo pressure gauge dial on rear-left
    dial_loc = (-0.182, 0.145, 0.118)
    add_beveled_cyl(f"{p}_DialPedestal", (-0.182, 0.145, 0.092), 0.014, 0.028, vertices=16, bevel_width=0.002, mat=m_gun, col=col)
    add_beveled_cyl(f"{p}_DialHousing", dial_loc, 0.032, 0.016, rot_euler=(math.radians(74), 0.0, math.radians(-16)), vertices=32, bevel_width=0.003, mat=m_chrome, col=col)
    add_beveled_cyl(f"{p}_DialFace", (-0.180, 0.138, 0.120), 0.025, 0.004, rot_euler=(math.radians(74), 0.0, math.radians(-16)), vertices=32, bevel_width=0.0005, mat=m_obs, col=col)
    add_torus_ring(f"{p}_DialRim", (-0.180, 0.136, 0.120), 0.026, 0.0022, rot_euler=(math.radians(74), 0.0, math.radians(-16)), mat=m_cryo, col=col)
    add_beveled_box(f"{p}_DialNeedle", (-0.178, 0.134, 0.122), (0.003, 0.022, 0.003), rot_euler=(math.radians(74), math.radians(38), math.radians(-16)), bevel_width=0.0004, mat=m_crimson, col=col)

    _add_control_knobs(col, p, m_chrome, m_gun, deck_z=0.080, positions=((-0.185, -0.148), (-0.148, -0.158)))
    _build_vinyl_platter(
        col, p, style, m_chrome,
        label_primary=(0.06, 0.16, 0.28),
        label_accent=(0.24, 0.88, 1.00),
        vinyl_tint=(0.020, 0.052, 0.105),
        kintsugi_rgb=(0.26, 0.86, 1.00),
    )
    _build_tonearm(col, p, m_gun, m_chrome, base_xy=(0.196, 0.128), deck_z=0.080, curved=False)


def _build_tramway_1987(col: bpy.types.Collection, style: str) -> None:
    p = "TT_Tram87"
    m_green = make_style_mat(f"{p}_TramGreen", (0.05, 0.24, 0.16), style=style, roughness=0.34, coat=0.35)
    m_cream = make_style_mat(f"{p}_TramCream", (0.86, 0.80, 0.66), style=style, roughness=0.38, coat=0.25)
    m_brass = make_style_mat(f"{p}_Brass", (0.82, 0.62, 0.24), style=style, metallic=0.92, roughness=0.24)
    m_wood = make_style_mat(f"{p}_Teak", (0.28, 0.13, 0.05), style=style, roughness=0.40)
    m_lamp = make_pbr_mat(f"{p}_WarmLamp", (1.00, 0.84, 0.48), roughness=0.15, emission=(1.00, 0.80, 0.42), emission_strength=4.5, ao_darken=0.0)

    _add_corner_feet(col, p, m_brass, dx=0.205, dy=0.162, radius=0.022, height=0.012)
    # Two-tone 1987 retro tram body (emerald lower skirt + cream waist + teak deck)
    add_beveled_box(f"{p}_EmeraldSkirt", (0.0, 0.0, 0.032), (0.47, 0.375, 0.042), bevel_width=0.008, mat=m_green, col=col)
    add_beveled_box(f"{p}_CreamWaist", (0.0, 0.0, 0.062), (0.462, 0.368, 0.022), bevel_width=0.005, mat=m_cream, col=col)
    add_beveled_box(f"{p}_TeakDeck", (0.0, 0.0, 0.077), (0.440, 0.348, 0.012), bevel_width=0.003, mat=m_wood, col=col)
    add_beveled_box(f"{p}_BrassRubRail", (0.0, 0.0, 0.051), (0.480, 0.384, 0.007), bevel_width=0.002, mat=m_brass, col=col)

    # Signature diamond brass scissor-gate lattice along left side
    for k in range(5):
        yc = -0.115 + k * 0.056
        for sign in (-1.0, 1.0):
            add_beveled_box(
                f"{p}_Scissor_{k}_{int(sign)}",
                loc=(-0.238, yc, 0.052),
                size=(0.006, 0.064, 0.005),
                rot_euler=(sign * math.radians(42.0), 0.0, 0.0),
                bevel_width=0.001,
                mat=m_brass,
                col=col,
            )
    add_beveled_box(f"{p}_GateRailTop", (-0.238, 0.0, 0.076), (0.009, 0.285, 0.007), bevel_width=0.0015, mat=m_brass, col=col)
    add_beveled_box(f"{p}_GateRailBot", (-0.238, 0.0, 0.028), (0.009, 0.285, 0.007), bevel_width=0.0015, mat=m_brass, col=col)

    # Twin vintage brass headlamps on front corners
    for sx in (-1.0, 1.0):
        add_beveled_cyl(f"{p}_Headlamp_{int(sx)}", (sx * 0.168, -0.192, 0.052), 0.018, 0.020, rot_euler=(math.pi * 0.5, 0.0, 0.0), vertices=24, bevel_width=0.002, mat=m_brass, col=col)
        add_uv_sphere(f"{p}_LampBulb_{int(sx)}", (sx * 0.168, -0.200, 0.052), radius=0.013, mat=m_lamp, col=col)

    # Rear miniature brass pantograph trolley bow & dome bell
    add_beveled_box(f"{p}_PantoBase", (0.0, 0.172, 0.094), (0.145, 0.036, 0.024), bevel_width=0.004, mat=m_green, col=col)
    for sx in (-1.0, 1.0):
        pts = [
            (sx * 0.052, 0.172, 0.104),
            (sx * 0.076, 0.192, 0.148),
            (sx * 0.048, 0.172, 0.188),
        ]
        add_tube_path(f"{p}_PantoArm_{int(sx)}", pts, radius=0.0032, mat=m_brass, col=col)
    add_beveled_box(f"{p}_PantoBow", (0.0, 0.172, 0.190), (0.135, 0.009, 0.007), bevel_width=0.0015, mat=m_brass, col=col)
    add_uv_sphere(f"{p}_TramBell", (-0.165, 0.145, 0.092), radius=0.020, scale=(1.0, 1.0, 0.72), mat=m_brass, col=col)

    _add_control_knobs(col, p, m_brass, m_green, deck_z=0.082, positions=((-0.192, -0.134), (-0.154, -0.148)))
    _build_vinyl_platter(
        col, p, style, m_brass,
        label_primary=(0.56, 0.08, 0.10),
        label_accent=(0.96, 0.78, 0.36),
        vinyl_tint=(0.014, 0.015, 0.018),
        glow_ring_rgb=(0.98, 0.74, 0.32),
    )
    _build_tonearm(col, p, m_green, m_brass, base_xy=(0.194, 0.126), deck_z=0.082, curved=True)


def _build_clockwork_reliquary(col: bpy.types.Collection, style: str) -> None:
    p = "TT_Clockwork"
    m_bronze = make_style_mat(f"{p}_DarkBronze", (0.14, 0.10, 0.08), style=style, metallic=0.82, roughness=0.38)
    m_brass = make_style_mat(f"{p}_GiltBrass", (0.78, 0.56, 0.22), style=style, metallic=0.92, roughness=0.24)
    m_obs = make_style_mat(f"{p}_Obsidian", (0.04, 0.04, 0.05), style=style, metallic=0.25, roughness=0.22, coat=0.55)
    m_tube = make_pbr_mat(f"{p}_TubeGlow", (1.00, 0.52, 0.14), roughness=0.10, emission=(1.00, 0.48, 0.12), emission_strength=4.6, ao_darken=0.0)

    _add_corner_feet(col, p, m_brass, dx=0.205, dy=0.165, radius=0.022, height=0.016)
    # Layered gothic reliquary chassis
    add_beveled_box(f"{p}_BaseTier", (0.0, 0.0, 0.032), (0.47, 0.38, 0.036), bevel_width=0.006, mat=m_obs, col=col)
    add_beveled_box(f"{p}_MidTier", (0.0, 0.0, 0.062), (0.44, 0.355, 0.030), bevel_width=0.005, mat=m_bronze, col=col)

    # Ornate pointed gothic corner finials
    for idx, (sx, sy) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
        add_beveled_cyl(f"{p}_CornerPost_{idx}", (sx * 0.214, sy * 0.168, 0.056), 0.016, 0.064, vertices=8, bevel_width=0.002, mat=m_brass, col=col, shade_smooth=False)
        add_beveled_cyl(f"{p}_Spire_{idx}", (sx * 0.214, sy * 0.168, 0.102), 0.015, 0.032, radius2=0.002, vertices=8, bevel_width=0.001, mat=m_brass, col=col, shade_smooth=False)

    # 4 glowing amber vacuum tubes in protective brass cages along the rear deck
    for idx, tx in enumerate((-0.115, -0.042, 0.032, 0.105)):
        ty = 0.168
        add_beveled_cyl(f"{p}_TubeSocket_{idx}", (tx, ty, 0.088), 0.018, 0.020, vertices=20, bevel_width=0.002, mat=m_brass, col=col)
        add_beveled_cyl(f"{p}_TubeCore_{idx}", (tx, ty, 0.125), 0.010, 0.054, vertices=20, bevel_width=0.002, mat=m_tube, col=col)
        add_uv_sphere(f"{p}_TubeTip_{idx}", (tx, ty, 0.152), radius=0.010, mat=m_tube, col=col)
        add_torus_ring(f"{p}_TubeCageTop_{idx}", (tx, ty, 0.145), 0.017, 0.0018, mat=m_brass, col=col)
        for k in range(3):
            ang = 2.0 * math.pi * k / 3.0
            add_beveled_cyl(
                f"{p}_CageBar_{idx}_{k}",
                loc=(tx + 0.017 * math.cos(ang), ty + 0.017 * math.sin(ang), 0.122),
                radius=0.0016,
                depth=0.052,
                vertices=8,
                bevel_width=0.0002,
                mat=m_brass,
                col=col,
            )

    # Exposed interlocking brass escapement gears on left deck
    for g_idx, (gx, gy, gr, teeth) in enumerate(((-0.188, 0.055, 0.028, 10), (-0.172, -0.002, 0.022, 8))):
        add_beveled_cyl(f"{p}_Gear_{g_idx}", (gx, gy, 0.082), gr, 0.008, vertices=20, bevel_width=0.0012, mat=m_brass, col=col)
        for k in range(teeth):
            ang = 2.0 * math.pi * k / float(teeth)
            add_beveled_box(
                f"{p}_GTooth_{g_idx}_{k}",
                loc=(gx + (gr + 0.003) * math.cos(ang), gy + (gr + 0.003) * math.sin(ang), 0.082),
                size=(0.009, 0.006, 0.007),
                rot_euler=(0.0, 0.0, ang),
                bevel_width=0.0008,
                mat=m_brass,
                col=col,
            )

    _add_control_knobs(col, p, m_brass, m_bronze, deck_z=0.078, positions=((-0.186, -0.136), (-0.148, -0.150)))
    _build_vinyl_platter(
        col, p, style, m_brass,
        label_primary=(0.34, 0.05, 0.08),
        label_accent=(0.98, 0.64, 0.24),
        vinyl_tint=(0.065, 0.012, 0.018),
        glow_ring_rgb=(1.00, 0.50, 0.14),
    )
    _build_tonearm(col, p, m_bronze, m_brass, base_xy=(0.194, 0.120), deck_z=0.078, curved=True)


def _build_porcelain_pavilion(col: bpy.types.Collection, style: str) -> None:
    p = "TT_Porcelain"
    m_ivory = make_style_mat(f"{p}_PorcelainIvory", (0.86, 0.88, 0.90), style=style, roughness=0.14, coat=0.85)
    m_cobalt = make_style_mat(f"{p}_CobaltGlaze", (0.06, 0.18, 0.48), style=style, roughness=0.16, coat=0.80)
    m_jade = make_style_mat(f"{p}_CeladonJade", (0.28, 0.58, 0.52), style=style, roughness=0.22, coat=0.65)
    m_gold = make_style_mat(f"{p}_GoldFiligree", (0.88, 0.68, 0.28), style=style, metallic=0.92, roughness=0.20)
    m_lantern = make_pbr_mat(f"{p}_WarmPaper", (1.00, 0.82, 0.50), roughness=0.30, emission=(1.00, 0.78, 0.42), emission_strength=3.0, ao_darken=0.0)

    # Glazed blue-and-white porcelain octagonal plinth (strictly within |X|<=0.25, |Y|<=0.21)
    add_beveled_cyl(f"{p}_FootRing", (0.0, 0.0, 0.014), 0.206, 0.028, rot_euler=(0, 0, math.pi / 8.0), vertices=8, bevel_width=0.004, mat=m_cobalt, col=col, shade_smooth=False)
    add_beveled_cyl(f"{p}_BodyPorc", (0.0, 0.0, 0.050), 0.200, 0.048, rot_euler=(0, 0, math.pi / 8.0), vertices=8, bevel_width=0.006, mat=m_ivory, col=col, shade_smooth=False)
    add_beveled_cyl(f"{p}_TopCobaltTrim", (0.0, 0.0, 0.077), 0.194, 0.010, rot_euler=(0, 0, math.pi / 8.0), vertices=8, bevel_width=0.002, mat=m_cobalt, col=col, shade_smooth=False)
    add_torus_ring(f"{p}_GoldWaist", (0.0, 0.0, 0.078), 0.188, 0.0032, major_seg=8, rot_euler=(0, 0, math.pi / 8.0), mat=m_gold, col=col)

    # Carved celadon-jade scroll rollers cradled cleanly against left & right octagonal flanks
    for sx in (-1.0, 1.0):
        add_beveled_cyl(f"{p}_JadeScroll_{int(sx)}", (sx * 0.198, 0.0, 0.056), 0.015, 0.225, rot_euler=(math.pi * 0.5, 0.0, 0.0), vertices=24, bevel_width=0.002, mat=m_jade, col=col)
        add_beveled_box(f"{p}_ScrollCradle_{int(sx)}", (sx * 0.190, 0.0, 0.030), (0.026, 0.155, 0.044), bevel_width=0.003, mat=m_cobalt, col=col)
        for sy in (-1.0, 1.0):
            add_beveled_cyl(f"{p}_ScrollCap_{int(sx)}_{int(sy)}", (sx * 0.198, sy * 0.120, 0.056), 0.020, 0.022, rot_euler=(math.pi * 0.5, 0.0, 0.0), vertices=20, bevel_width=0.003, mat=m_gold, col=col)

    # Sculpted pavilion pillars grounded solidly on porcelain rear deck + upturned eaves (Z <= 0.21 m)
    for sx in (-1.0, 1.0):
        add_beveled_box(f"{p}_PillarFoot_{int(sx)}", (sx * 0.132, 0.140, 0.072), (0.032, 0.032, 0.032), bevel_width=0.003, mat=m_cobalt, col=col)
        add_beveled_cyl(f"{p}_Pillar_{int(sx)}", (sx * 0.132, 0.140, 0.132), 0.011, 0.106, vertices=16, bevel_width=0.0015, mat=m_cobalt, col=col)
        add_beveled_box(
            f"{p}_UpturnedEave_{int(sx)}",
            loc=(sx * 0.152, 0.142, 0.192),
            size=(0.084, 0.044, 0.012),
            rot_euler=(0.0, -sx * math.radians(16.0), 0.0),
            bevel_width=0.003,
            mat=m_cobalt,
            col=col,
        )
        # Hanging miniature golden lantern under each eave
        add_uv_sphere(f"{p}_Lantern_{int(sx)}", (sx * 0.160, 0.134, 0.166), radius=0.012, scale=(0.85, 0.85, 1.25), mat=m_lantern, col=col)
    add_beveled_box(f"{p}_EaveBeam", (0.0, 0.142, 0.184), (0.292, 0.036, 0.016), bevel_width=0.004, mat=m_ivory, col=col)
    add_beveled_box(f"{p}_RidgeGold", (0.0, 0.142, 0.196), (0.282, 0.012, 0.008), bevel_width=0.002, mat=m_gold, col=col)

    _add_control_knobs(col, p, m_gold, m_cobalt, deck_z=0.080, positions=((-0.175, -0.142), (-0.138, -0.155)))
    _build_vinyl_platter(
        col, p, style, m_gold,
        label_primary=(0.88, 0.90, 0.92),
        label_accent=(0.08, 0.24, 0.58),
        vinyl_tint=(0.022, 0.055, 0.120),
        glow_ring_rgb=(0.34, 0.78, 0.96),
    )
    _build_tonearm(col, p, m_cobalt, m_gold, base_xy=(0.186, 0.118), deck_z=0.080, curved=True)


def _build_grand_opera(col: bpy.types.Collection, style: str) -> None:
    p = "TT_Opera"
    m_velvet = make_style_mat(f"{p}_CrimsonVelvet", (0.42, 0.03, 0.06), style=style, roughness=0.78)
    m_mahog = make_style_mat(f"{p}_DarkMahogany", (0.14, 0.04, 0.03), style=style, roughness=0.30, coat=0.45)
    m_gold = make_style_mat(f"{p}_BaroqueGold", (0.88, 0.66, 0.22), style=style, metallic=0.94, roughness=0.22)
    m_bulb = make_pbr_mat(f"{p}_Footlight", (1.00, 0.84, 0.48), roughness=0.12, emission=(1.00, 0.80, 0.42), emission_strength=4.4, ao_darken=0.0)

    _add_corner_feet(col, p, m_gold, dx=0.205, dy=0.162, radius=0.024, height=0.014)
    # Baroque curved-apron opera plinth
    add_beveled_box(f"{p}_MahogBase", (0.0, 0.0, 0.034), (0.47, 0.375, 0.042), bevel_width=0.008, mat=m_mahog, col=col)
    add_beveled_box(f"{p}_VelvetDeck", (0.0, 0.0, 0.068), (0.445, 0.352, 0.026), bevel_width=0.006, mat=m_velvet, col=col)
    add_beveled_box(f"{p}_GoldMolding", (0.0, 0.0, 0.056), (0.478, 0.382, 0.009), bevel_width=0.003, mat=m_gold, col=col)

    # Row of 7 warm glowing brass footlight globes along front apron
    for k in range(7):
        fx = -0.156 + k * 0.052
        add_beveled_cyl(f"{p}_FootCup_{k}", (fx, -0.184, 0.082), 0.009, 0.008, vertices=16, bevel_width=0.001, mat=m_gold, col=col)
        add_uv_sphere(f"{p}_FootBulb_{k}", (fx, -0.184, 0.090), radius=0.0075, mat=m_bulb, col=col)

    # Sculpted gilded proscenium arch & crimson velvet valance framing the rear edge (Z <= 0.235 m)
    for sx in (-1.0, 1.0):
        add_beveled_cyl(f"{p}_Col_{int(sx)}", (sx * 0.180, 0.162, 0.134), 0.018, 0.112, vertices=20, bevel_width=0.0025, mat=m_gold, col=col)
        add_beveled_box(f"{p}_ColCap_{int(sx)}", (sx * 0.180, 0.162, 0.194), (0.044, 0.044, 0.016), bevel_width=0.003, mat=m_gold, col=col)
        # Pleated velvet side curtain swag
        for dr in range(3):
            add_beveled_cyl(
                f"{p}_Drape_{int(sx)}_{dr}",
                loc=(sx * (0.154 - dr * 0.011), 0.166, 0.136),
                radius=0.011,
                depth=0.102,
                vertices=16,
                bevel_width=0.002,
                mat=m_velvet,
                col=col,
            )

    # Curved golden arch lintel + central gilded crest medallion
    arch_pts = []
    for k in range(13):
        t = -1.0 + 2.0 * k / 12.0
        ax = t * 0.182
        az = 0.196 + 0.032 * (1.0 - t * t)
        arch_pts.append((ax, 0.162, az))
    add_tube_path(f"{p}_GoldArch", arch_pts, radius=0.011, bevel_resolution=8, mat=m_gold, col=col)
    add_beveled_cyl(f"{p}_CrestMedallion", (0.0, 0.156, 0.228), 0.022, 0.012, rot_euler=(math.pi * 0.5, 0.0, 0.0), vertices=24, bevel_width=0.002, mat=m_gold, col=col)

    _add_control_knobs(col, p, m_gold, m_mahog, deck_z=0.080, positions=((-0.195, -0.135), (-0.158, -0.148)))
    _build_vinyl_platter(
        col, p, style, m_gold,
        label_primary=(0.48, 0.04, 0.07),
        label_accent=(0.98, 0.76, 0.30),
        vinyl_tint=(0.055, 0.008, 0.015),
        glow_ring_rgb=(1.00, 0.68, 0.24),
    )
    _build_tonearm(col, p, m_mahog, m_gold, base_xy=(0.192, 0.118), deck_z=0.080, curved=True)


def _build_cathedral_organ(col: bpy.types.Collection, style: str) -> None:
    p = "TT_Organ"
    m_walnut = make_style_mat(f"{p}_DarkWalnut", (0.13, 0.07, 0.04), style=style, roughness=0.38, coat=0.25)
    m_gold = make_style_mat(f"{p}_OrganGold", (0.86, 0.64, 0.22), style=style, metallic=0.94, roughness=0.20)
    m_bronze = make_style_mat(f"{p}_LiturgicalBronze", (0.34, 0.24, 0.12), style=style, metallic=0.84, roughness=0.32)
    m_amber = make_pbr_mat(f"{p}_CandleGlow", (1.00, 0.74, 0.28), roughness=0.16, emission=(1.00, 0.70, 0.22), emission_strength=3.6, ao_darken=0.0)

    _add_corner_feet(col, p, m_bronze, dx=0.206, dy=0.162, radius=0.022, height=0.014)
    # Cathedral console cabinet
    add_beveled_box(f"{p}_ConsoleBase", (0.0, 0.0, 0.036), (0.47, 0.38, 0.046), bevel_width=0.007, mat=m_walnut, col=col)
    add_beveled_box(f"{p}_ConsoleDeck", (0.0, 0.0, 0.069), (0.448, 0.356, 0.024), bevel_width=0.005, mat=m_walnut, col=col)
    add_beveled_box(f"{p}_BrassTrimBand", (0.0, 0.0, 0.058), (0.476, 0.384, 0.008), bevel_width=0.002, mat=m_gold, col=col)

    # Carved gothic stop-knobs frieze on left apron
    for k in range(5):
        add_beveled_cyl(f"{p}_OrganStop_{k}", (-0.212, -0.095 + k * 0.044, 0.084), 0.009, 0.010, vertices=16, bevel_width=0.0015, mat=m_gold, col=col)

    # Symmetrical ranked golden organ pipe towers behind the platter (11 pipes, dramatic V-crest capped Z <= 0.24 m)
    add_beveled_box(f"{p}_PipeChest", (0.0, 0.168, 0.092), (0.365, 0.048, 0.034), bevel_width=0.004, mat=m_walnut, col=col)
    add_beveled_box(f"{p}_PipeBar", (0.0, 0.168, 0.148), (0.355, 0.014, 0.010), bevel_width=0.002, mat=m_bronze, col=col)
    pipe_specs = [
        (-0.155, 0.132, 0.014), (-0.124, 0.114, 0.012), (-0.095, 0.096, 0.011),
        (-0.068, 0.082, 0.010), (-0.040, 0.098, 0.011), (0.000, 0.136, 0.015),
        (0.040, 0.098, 0.011), (0.068, 0.082, 0.010), (0.095, 0.096, 0.011),
        (0.124, 0.114, 0.012), (0.155, 0.132, 0.014),
    ]
    for idx, (px, ph, pr) in enumerate(pipe_specs):
        z_bot = 0.104
        add_beveled_cyl(f"{p}_PipeFoot_{idx}", (px, 0.168, z_bot + 0.010), pr * 0.42, 0.020, radius2=pr, vertices=20, bevel_width=0.001, mat=m_bronze, col=col)
        add_beveled_cyl(f"{p}_PipeBody_{idx}", (px, 0.168, z_bot + 0.020 + ph * 0.5), pr, ph, vertices=20, bevel_width=0.0015, mat=m_gold, col=col)

    # Warm candlelit sconces flanking the pipe chest
    for sx in (-1.0, 1.0):
        add_uv_sphere(f"{p}_SconceGlow_{int(sx)}", (sx * 0.192, 0.156, 0.118), radius=0.009, scale=(0.8, 0.8, 1.35), mat=m_amber, col=col)

    _add_control_knobs(col, p, m_gold, m_bronze, deck_z=0.081, positions=((-0.188, -0.142), (-0.152, -0.154)))
    _build_vinyl_platter(
        col, p, style, m_gold,
        label_primary=(0.14, 0.08, 0.04),
        label_accent=(0.98, 0.78, 0.34),
        vinyl_tint=(0.016, 0.014, 0.016),
        kintsugi_rgb=(0.98, 0.76, 0.26),
    )
    _build_tonearm(col, p, m_bronze, m_gold, base_xy=(0.194, 0.118), deck_z=0.081, curved=True)


_BUILDERS = {
    "orbital_engine": _build_orbital_engine,
    "brass_orrery": _build_brass_orrery,
    "cryo_chess": _build_cryo_chess,
    "tramway_1987": _build_tramway_1987,
    "clockwork_reliquary": _build_clockwork_reliquary,
    "porcelain_pavilion": _build_porcelain_pavilion,
    "grand_opera": _build_grand_opera,
    "cathedral_organ": _build_cathedral_organ,
}


def build_turntable(
    theme: str,
    style: str = "arcane",
    collection: Optional[bpy.types.Collection] = None,
) -> bpy.types.Collection:
    """Build any of the 8 sculptural turntables cleanly within the locked spatial contract."""
    key = (theme or "brass_orrery").strip().lower()
    if key not in TURNTABLE_CATALOG:
        raise ValueError(f"Unknown turntable theme {theme!r}. Available: {sorted(TURNTABLE_CATALOG)}")

    meta = TURNTABLE_CATALOG[key]
    col = collection if collection is not None else ensure_collection(f"01_Turntable_{key}")

    _BUILDERS[key](col, style=(style or "arcane").lower())

    # Standardized front anti-washout beveled plaque (always crisp & unclipped in #27 hero camera)
    make_anti_washout_plaque(
        name=f"TT_{key}_Plaque",
        label_top=str(meta["label_top"]),
        label_bottom=str(meta["label_bottom"]),
        loc=(0.0, -0.200, 0.036),
        rot_euler=(math.radians(64.0), 0.0, 0.0),
        width=0.148,
        height=0.044,
        col=col,
        accent_rgb=meta["accent_rgb"],
    )
    return col


# ---------------------------------------------------------------------------
# Standalone CLI Entrypoint
# ---------------------------------------------------------------------------

def _parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser(description="Build any of 8 procedural sculptural turntables (v3.0).")
    ap.add_argument("--theme", choices=tuple(sorted(TURNTABLE_CATALOG.keys())), default="brass_orrery")
    ap.add_argument("--style", choices=("pbr", "arcane", "cel"), default="arcane")
    ap.add_argument("--out", type=Path, default=None, help="Optional output .blend path")
    ap.add_argument("--render", type=Path, default=None, help="Optional preview PNG render path")
    ap.add_argument("--width", type=int, default=1280)
    ap.add_argument("--height", type=int, default=720)
    ap.add_argument("--samples", type=int, default=48)
    ap.add_argument("--device", type=str, default="AUTO")
    return ap.parse_args(argv)


def main() -> int:
    args = _parse_args()
    clear_scene()
    scene = bpy.context.scene

    tt_col = build_turntable(args.theme, style=args.style)
    # Subtle studio floor sweep for standalone turntable preview
    fl_col = ensure_collection("00_Preview_Sweep")
    m_floor = make_pbr_mat("Preview_Floor", (0.015, 0.018, 0.025), roughness=0.45, coat=0.18, ao_darken=0.0)
    add_beveled_cyl("Studio_Floor", (0.0, 0.0, -0.012), 1.8, 0.024, vertices=48, bevel_width=0.002, mat=m_floor, col=fl_col)

    mood = str(TURNTABLE_CATALOG[args.theme]["mood"])
    setup_locked_camera(scene, mode="turntable_closeup")
    setup_3layer_lighting(scene, mood=mood, style=args.style, turntable_col=tt_col)
    backend = setup_render(scene, style=args.style, width=args.width, height=args.height, samples=args.samples, device=args.device)
    print(f"[turntable_pack] Built {args.theme} ({args.style}, mood={mood}, backend={backend}, objs={len(tt_col.all_objects)})")

    if args.out is not None:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(args.out.resolve()), compress=True)
        print(f"[turntable_pack] Saved {args.out}")

    if args.render is not None:
        args.render.parent.mkdir(parents=True, exist_ok=True)
        scene.render.filepath = str(args.render.resolve())
        bpy.ops.render.render(write_still=True)
        print(f"[turntable_pack] Rendered {args.render}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
