#!/usr/bin/env python3
"""Six 100% Procedural Modular Foreground Stages for 3-Layer Vinyl Short Films.

Zero external textures, zero external fonts, and zero copyrighted assets.
Every stage obeys the locked v3.0 3-Layer Spatial Contract (1 BU = 1.0 m, Z-up):
  - Turntable landing pad sits centered at ``(0, 0, 0)`` with flat top ``Z <= 0.0``.
  - Strict turntable clearance box ``|X| <= 0.275 m, |Y| <= 0.235 m, Z > 0.0``
    remains 100% unobstructed so ANY of the 8 modular turntables drops in cleanly.
  - Sculpted foreground props & architectural framing flank left/right wings
    (``|X| in [0.29, 0.72]``) and front apron (``Y in [-0.42, -0.25]``, low center
    profile preserving turntable plaque sightlines).
  - Hard rear cliff boundary ``Y <= +0.42 m`` (never protruding past ``+0.44 m``
    into the ``Y >= +0.58 m`` modular backdrop zone).

Included Stage Themes (``STAGE_CATALOG``):
  1. ``polar_mining_pit``    — Industrial steel deck, hazard stripes, miniature ore
                               transport truck, gantry crane & telemetry console.
  2. ``rain_tram_alley``     — Wet cobblestone street, sunken twin steel tram rails,
                               glowing vintage streetlamp, retro storefront canopy
                               & mirror rain puddles.
  3. ``obsidian_altar``      — Cracked obsidian stone dais inlaid with glowing molten
                               kintsugi gold veins, brass candle stands & gothic steps.
  4. ``lotus_mirror_pier``   — Dark mirror-water lotus pond, carved timber pavilion
                               railing, stone lanterns & crimson floating petals.
  5. ``opera_velvet_stage``  — Curved mahogany theater apron, plush crimson velvet
                               drapes, brass footlights & antique porcelain teacup.
  6. ``mariner_trunk_desk``  — Vintage brass-riveted steamer trunk tabletop, unfurled
                               parchment sea-chart, brass compass, spyglass & watch.

Usage:
    blender -b --python stage_pack.py -- --list
    blender -b --python stage_pack.py -- --theme mariner_trunk_desk --style arcane --out ./stage.blend
    blender -b --python stage_pack.py -- --theme polar_mining_pit --style pbr --render ./preview.png
"""

from __future__ import annotations

import argparse
import math
import random
import sys
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Optional, Sequence, Tuple

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

_THIS_DIR = Path(__file__).resolve().parent
_PARENT_DIR = _THIS_DIR.parent
for _p in (str(_PARENT_DIR), str(_THIS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

try:
    from modular_3layer import stylized_kit as kit  # type: ignore
except ImportError:
    try:
        import stylized_kit as kit  # type: ignore
    except ImportError:
        kit = None  # type: ignore


# ---------------------------------------------------------------------------
# Locked v3.0 Spatial Contract Constants (1 BU = 1.0 m, Z-up)
# ---------------------------------------------------------------------------

FLOOR_Z: float = 0.0
CLEARANCE_HALF_X: float = 0.275
CLEARANCE_HALF_Y: float = 0.235
MAX_REAR_Y: float = 0.420
DECK_HALF_X: float = 0.880
DECK_MIN_Y: float = -0.440

VALID_STYLES = ("pbr", "arcane", "cel")


# ---------------------------------------------------------------------------
# Stylized Kit Bridge + Complete Blender 5.3 Standalone Fallbacks
# ---------------------------------------------------------------------------


def _ensure_collection(name: str, parent: Optional[bpy.types.Collection] = None) -> bpy.types.Collection:
    if kit is not None and hasattr(kit, "ensure_collection"):
        return kit.ensure_collection(name, parent=parent)
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        target = parent if parent is not None else bpy.context.scene.collection
        target.children.link(col)
    return col


def _clear_scene() -> None:
    if kit is not None and hasattr(kit, "clear_scene"):
        kit.clear_scene()
        return
    bpy.ops.wm.read_factory_settings(use_empty=True)


def _set_bsdf_input(bsdf: bpy.types.Node, names: Sequence[str], value: Any) -> None:
    for n in names:
        sock = bsdf.inputs.get(n)
        if sock is not None:
            sock.default_value = value
            return


def _make_pbr_mat(
    name: str,
    base_color: Tuple[float, float, float],
    metallic: float = 0.0,
    roughness: float = 0.40,
    emission: Optional[Tuple[float, float, float]] = None,
    emission_strength: float = 0.0,
    coat: float = 0.0,
    bump_scale: float = 25.0,
    bump_strength: float = 0.08,
) -> bpy.types.Material:
    if kit is not None and hasattr(kit, "make_pbr_mat"):
        return kit.make_pbr_mat(
            name,
            base_color,
            metallic=metallic,
            roughness=roughness,
            emission=emission,
            emission_strength=emission_strength,
            coat=coat,
            bump_scale=bump_scale,
            bump_strength=bump_strength,
        )
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    _set_bsdf_input(bsdf, ("Base Color",), (*base_color, 1.0))
    _set_bsdf_input(bsdf, ("Metallic",), metallic)
    _set_bsdf_input(bsdf, ("Roughness",), roughness)
    _set_bsdf_input(bsdf, ("Coat Weight", "Clearcoat"), coat)
    if emission is not None and emission_strength > 0.0:
        _set_bsdf_input(bsdf, ("Emission Color", "Emission"), (*emission, 1.0))
        _set_bsdf_input(bsdf, ("Emission Strength",), emission_strength)

    if bump_strength > 0.001:
        tex_coord = nt.nodes.new("ShaderNodeTexCoord")
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = bump_scale
        noise.inputs["Detail"].default_value = 6.0
        noise.inputs["Roughness"].default_value = 0.60
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_strength
        bump.inputs["Distance"].default_value = 0.004
        nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _make_impasto_mat(
    name: str,
    base_color: Tuple[float, float, float],
    accent_color: Optional[Tuple[float, float, float]] = None,
    metallic: float = 0.0,
    roughness: float = 0.55,
    brush_scale: float = 18.0,
) -> bpy.types.Material:
    if kit is not None and hasattr(kit, "make_impasto_mat"):
        return kit.make_impasto_mat(
            name,
            base_color,
            accent_color=accent_color,
            metallic=metallic,
            roughness=roughness,
            brush_scale=brush_scale,
        )
    acc = accent_color or tuple(min(1.0, c * 1.25 + 0.015) for c in base_color)
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (brush_scale, brush_scale * 2.2, brush_scale)
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 1.6
    noise.inputs["Detail"].default_value = 7.0
    noise.inputs["Distortion"].default_value = 0.65

    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs["A"].default_value = (*base_color, 1.0)
    mix.inputs["B"].default_value = (*acc, 1.0)

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.14
    bump.inputs["Distance"].default_value = 0.005

    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], mix.inputs["Factor"])
    nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    _set_bsdf_input(bsdf, ("Metallic",), metallic)
    _set_bsdf_input(bsdf, ("Roughness",), roughness)
    return mat


def _make_cel_mat(
    name: str,
    lit_color: Tuple[float, float, float],
    shadow_color: Tuple[float, float, float],
    rim_color: Optional[Tuple[float, float, float]] = None,
) -> bpy.types.Material:
    if kit is not None and hasattr(kit, "make_cel_mat"):
        return kit.make_cel_mat(name, lit_color, shadow_color, rim_color=rim_color)
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    dot = nt.nodes.new("ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    dot.inputs[1].default_value = (0.35, -0.55, 0.76)

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (*shadow_color, 1.0)
    ramp.color_ramp.elements[1].position = 0.18
    ramp.color_ramp.elements[1].color = (*lit_color, 1.0)

    nt.links.new(geom.outputs["Normal"], dot.inputs[0])
    nt.links.new(dot.outputs["Value"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    _set_bsdf_input(bsdf, ("Roughness",), 0.78)
    _set_bsdf_input(bsdf, ("Specular IOR Level",), 0.12)
    if rim_color is not None:
        lw = nt.nodes.new("ShaderNodeLayerWeight")
        lw.inputs["Blend"].default_value = 0.28
        nt.links.new(lw.outputs["Facing"], bsdf.inputs["Emission Strength"])
        _set_bsdf_input(bsdf, ("Emission Color", "Emission"), (*rim_color, 1.0))
    return mat


def _style_mat(
    style: str,
    name: str,
    base_color: Tuple[float, float, float],
    *,
    accent_color: Optional[Tuple[float, float, float]] = None,
    shadow_color: Optional[Tuple[float, float, float]] = None,
    rim_color: Optional[Tuple[float, float, float]] = None,
    metallic: float = 0.0,
    roughness: float = 0.45,
    coat: float = 0.0,
    bump_scale: float = 24.0,
    bump_strength: float = 0.09,
    brush_scale: float = 18.0,
) -> bpy.types.Material:
    """Unified style-aware material factory for PBR / Arcane Impasto / Cel modes."""
    full_name = f"{name}_{style}"
    if style == "arcane":
        acc = accent_color or tuple(min(1.0, c * 1.28 + 0.014) for c in base_color)
        mat = _make_impasto_mat(
            full_name,
            base_color,
            accent_color=acc,
            metallic=metallic,
            roughness=min(0.92, roughness + (0.04 if metallic < 0.3 else 0.0)),
            brush_scale=brush_scale,
        )
        if coat > 0.05 and mat.use_nodes:
            for node in mat.node_tree.nodes:
                if node.type == "BSDF_PRINCIPLED":
                    _set_bsdf_input(node, ("Coat Weight", "Clearcoat"), coat * 0.75)
        return mat
    if style == "cel":
        sh = shadow_color or tuple(max(0.002, c * 0.36) for c in base_color)
        lit = accent_color or tuple(min(1.0, c * 1.15) for c in base_color)
        return _make_cel_mat(full_name, lit, sh, rim_color=rim_color)
    return _make_pbr_mat(
        full_name,
        base_color,
        metallic=metallic,
        roughness=roughness,
        coat=coat,
        bump_scale=bump_scale,
        bump_strength=bump_strength,
    )


def _emissive_mat(
    style: str,
    name: str,
    color: Tuple[float, float, float],
    strength: float = 4.0,
    roughness: float = 0.22,
) -> bpy.types.Material:
    mult = 1.0 if style == "pbr" else (0.92 if style == "arcane" else 1.08)
    return _make_pbr_mat(
        f"{name}_{style}",
        tuple(min(1.0, c * 0.45) for c in color),
        metallic=0.0,
        roughness=roughness,
        emission=color,
        emission_strength=strength * mult,
        bump_strength=0.0,
    )


def _mirror_water_mat(style: str, name: str, tint: Tuple[float, float, float]) -> bpy.types.Material:
    """Dark nocturnal mirror-water pond shader with dual-scale pond ripples (no harsh studio softbox glare)."""
    mat = bpy.data.materials.get(f"{name}_{style}") or bpy.data.materials.new(f"{name}_{style}")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    _set_bsdf_input(bsdf, ("Base Color",), (*tint, 1.0))
    _set_bsdf_input(bsdf, ("Metallic",), 0.04 if style != "cel" else 0.0)
    _set_bsdf_input(bsdf, ("Roughness",), 0.085 if style != "cel" else 0.11)
    _set_bsdf_input(bsdf, ("Coat Weight", "Clearcoat"), 0.55)
    _set_bsdf_input(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.09)
    _set_bsdf_input(bsdf, ("Specular IOR Level",), 0.42)

    tc = nt.nodes.new("ShaderNodeTexCoord")
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "RINGS"
    wave.rings_direction = "Z"
    wave.inputs["Scale"].default_value = 14.0
    wave.inputs["Distortion"].default_value = 4.2
    wave.inputs["Detail"].default_value = 4.0

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 26.0
    noise.inputs["Detail"].default_value = 5.0
    noise.inputs["Roughness"].default_value = 0.55

    mix_h = nt.nodes.new("ShaderNodeMix")
    mix_h.data_type = "FLOAT"
    mix_h.inputs["Factor"].default_value = 0.45

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.095 if style != "cel" else 0.05
    bump.inputs["Distance"].default_value = 0.004

    nt.links.new(tc.outputs["Object"], wave.inputs["Vector"])
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(wave.outputs["Fac"], mix_h.inputs["A"])
    nt.links.new(noise.outputs["Fac"], mix_h.inputs["B"])
    nt.links.new(mix_h.outputs["Result"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _parchment_chart_mat(style: str, name: str) -> bpy.types.Material:
    """100% procedural antique parchment sea-chart shader with weathered sepia washes & delicate rhumb grid."""
    mat = bpy.data.materials.get(f"{name}_{style}") or bpy.data.materials.new(f"{name}_{style}")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 7.5
    noise.inputs["Detail"].default_value = 7.0
    noise.inputs["Roughness"].default_value = 0.68

    mix_paper = nt.nodes.new("ShaderNodeMix")
    mix_paper.data_type = "RGBA"
    mix_paper.inputs["A"].default_value = (0.30, 0.21, 0.11, 1.0)
    mix_paper.inputs["B"].default_value = (0.56, 0.44, 0.27, 1.0)

    # Organic antique sepia coastline patches via Voronoi/Noise threshold
    coast = nt.nodes.new("ShaderNodeTexNoise")
    coast.inputs["Scale"].default_value = 11.0
    coast.inputs["Detail"].default_value = 5.0
    coast.inputs["Distortion"].default_value = 0.8
    ramp_coast = nt.nodes.new("ShaderNodeValToRGB")
    ramp_coast.color_ramp.elements[0].position = 0.50
    ramp_coast.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ramp_coast.color_ramp.elements[1].position = 0.62
    ramp_coast.color_ramp.elements[1].color = (0.42, 0.42, 0.42, 1.0)

    mix_coast = nt.nodes.new("ShaderNodeMix")
    mix_coast.data_type = "RGBA"
    mix_coast.inputs["B"].default_value = (0.20, 0.14, 0.075, 1.0)

    # Faint antique latitude/longitude rhumb lines
    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.offset = 0.0
    brick.inputs["Scale"].default_value = 14.0
    brick.inputs["Mortar Size"].default_value = 0.012
    brick.inputs["Mortar Smooth"].default_value = 0.35
    brick.inputs["Brick Width"].default_value = 0.5
    brick.inputs["Row Height"].default_value = 0.5

    math_ink = nt.nodes.new("ShaderNodeMath")
    math_ink.operation = "MULTIPLY"
    math_ink.inputs[1].default_value = 0.38

    mix_ink = nt.nodes.new("ShaderNodeMix")
    mix_ink.data_type = "RGBA"
    mix_ink.inputs["B"].default_value = (0.14, 0.09, 0.048, 1.0)

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.07
    bump.inputs["Distance"].default_value = 0.002

    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(tc.outputs["Object"], coast.inputs["Vector"])
    nt.links.new(tc.outputs["Object"], brick.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], mix_paper.inputs["Factor"])
    nt.links.new(coast.outputs["Fac"], ramp_coast.inputs["Fac"])
    nt.links.new(mix_paper.outputs["Result"], mix_coast.inputs["A"])
    nt.links.new(ramp_coast.outputs["Color"], mix_coast.inputs["Factor"])
    nt.links.new(brick.outputs["Fac"], math_ink.inputs[0])
    nt.links.new(mix_coast.outputs["Result"], mix_ink.inputs["A"])
    nt.links.new(math_ink.outputs["Value"], mix_ink.inputs["Factor"])
    nt.links.new(mix_ink.outputs["Result"], bsdf.inputs["Base Color"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    _set_bsdf_input(bsdf, ("Roughness",), 0.80)
    _set_bsdf_input(bsdf, ("Specular IOR Level",), 0.12)
    return mat


def _telemetry_screen_mat(style: str, name: str) -> bpy.types.Material:
    """100% procedural cyan industrial radar/waveform display screen (calibrated not to clip white)."""
    mat = bpy.data.materials.get(f"{name}_{style}") or bpy.data.materials.new(f"{name}_{style}")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.offset = 0.0
    brick.inputs["Scale"].default_value = 34.0
    brick.inputs["Mortar Size"].default_value = 0.16
    brick.inputs["Brick Width"].default_value = 0.35
    brick.inputs["Row Height"].default_value = 0.35

    mix_col = nt.nodes.new("ShaderNodeMix")
    mix_col.data_type = "RGBA"
    mix_col.inputs["A"].default_value = (0.008, 0.055, 0.095, 1.0)
    mix_col.inputs["B"].default_value = (0.08, 0.72, 0.92, 1.0)

    nt.links.new(tc.outputs["Object"], brick.inputs["Vector"])
    nt.links.new(brick.outputs["Fac"], mix_col.inputs["Factor"])
    nt.links.new(mix_col.outputs["Result"], bsdf.inputs["Base Color"])
    nt.links.new(mix_col.outputs["Result"], bsdf.inputs["Emission Color"])
    _set_bsdf_input(bsdf, ("Emission Strength",), 1.85 if style != "cel" else 2.2)
    _set_bsdf_input(bsdf, ("Roughness",), 0.18)
    _set_bsdf_input(bsdf, ("Coat Weight", "Clearcoat"), 0.75)
    return mat


def _add_stage_light(
    col: bpy.types.Collection,
    name: str,
    loc: Tuple[float, float, float],
    energy: float,
    color: Tuple[float, float, float],
    radius: float = 0.025,
) -> bpy.types.Object:
    """Subtle practical accent light scoped strictly to foreground stage props."""
    ld = bpy.data.lights.new(name, type="POINT")
    ld.energy = energy
    ld.color = color
    ld.shadow_soft_size = radius
    lo = bpy.data.objects.new(name, ld)
    lo.location = loc
    col.objects.link(lo)
    return lo


# ---------------------------------------------------------------------------
# High-Craft BMesh Geometry Primitives
# ---------------------------------------------------------------------------


def _tag_faces(verts: Iterable[bmesh.types.BMVert], mi: int, smooth: bool) -> None:
    seen = set()
    for v in verts:
        for f in v.link_faces:
            if f not in seen:
                seen.add(f)
                f.material_index = mi
                f.smooth = smooth


def _xform_mat(
    loc: Tuple[float, float, float] = (0.0, 0.0, 0.0),
    rot: Tuple[float, float, float] = (0.0, 0.0, 0.0),
    scale: Tuple[float, float, float] = (1.0, 1.0, 1.0),
) -> Matrix:
    m = Matrix.Translation(Vector(loc))
    if rot != (0.0, 0.0, 0.0):
        m = m @ Euler(rot, "XYZ").to_matrix().to_4x4()
    if scale != (1.0, 1.0, 1.0):
        s = Matrix.Diagonal((scale[0], scale[1], scale[2], 1.0))
        m = m @ s
    return m


def _bm_box(
    bm: bmesh.types.BMesh,
    loc: Tuple[float, float, float],
    size: Tuple[float, float, float],
    *,
    mi: int = 0,
    bevel: float = 0.0,
    segments: int = 2,
    rot: Tuple[float, float, float] = (0.0, 0.0, 0.0),
    smooth: bool = False,
    xform: Optional[Matrix] = None,
) -> None:
    """Add a centered box with optional chamfer/bevel and arbitrary transform."""
    tmp = bmesh.new()
    bmesh.ops.create_cube(tmp, size=1.0)
    bmesh.ops.scale(tmp, vec=Vector(size), verts=tmp.verts)
    if bevel > 1e-5:
        max_b = min(size[0], size[1], size[2]) * 0.42
        bmesh.ops.bevel(
            tmp,
            geom=list(tmp.edges),
            offset=min(bevel, max_b),
            segments=segments,
            affect="EDGES",
            clamp_overlap=True,
        )
    m = _xform_mat(loc, rot)
    if xform is not None:
        m = xform @ m
    bmesh.ops.transform(tmp, matrix=m, verts=tmp.verts)
    _copy_tmp_into_bm(tmp, bm, mi=mi, smooth=smooth)
    tmp.free()


def _bm_cyl(
    bm: bmesh.types.BMesh,
    loc: Tuple[float, float, float],
    r1: float,
    r2: float,
    depth: float,
    *,
    seg: int = 24,
    mi: int = 0,
    bevel: float = 0.0,
    rot: Tuple[float, float, float] = (0.0, 0.0, 0.0),
    smooth: bool = True,
    xform: Optional[Matrix] = None,
) -> None:
    """Add a vertical cylinder/frustum with optional end-cap bevel."""
    tmp = bmesh.new()
    bmesh.ops.create_cone(
        tmp,
        cap_ends=True,
        cap_tris=False,
        segments=seg,
        radius1=r1,
        radius2=r2,
        depth=depth,
    )
    if bevel > 1e-5 and min(r1, r2) > bevel * 1.4 and depth > bevel * 2.5:
        cap_edges = [e for e in tmp.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-4]
        if cap_edges:
            bmesh.ops.bevel(
                tmp,
                geom=cap_edges,
                offset=bevel,
                segments=2,
                affect="EDGES",
                clamp_overlap=True,
            )
    m = _xform_mat(loc, rot)
    if xform is not None:
        m = xform @ m
    bmesh.ops.transform(tmp, matrix=m, verts=tmp.verts)
    _copy_tmp_into_bm(tmp, bm, mi=mi, smooth=smooth)
    tmp.free()


def _bm_sphere(
    bm: bmesh.types.BMesh,
    loc: Tuple[float, float, float],
    radius: float,
    *,
    u_seg: int = 16,
    v_seg: int = 10,
    scale: Tuple[float, float, float] = (1.0, 1.0, 1.0),
    rot: Tuple[float, float, float] = (0.0, 0.0, 0.0),
    mi: int = 0,
    smooth: bool = True,
    xform: Optional[Matrix] = None,
) -> None:
    tmp = bmesh.new()
    bmesh.ops.create_uvsphere(tmp, u_segments=u_seg, v_segments=v_seg, radius=radius)
    m = _xform_mat(loc, rot, scale)
    if xform is not None:
        m = xform @ m
    bmesh.ops.transform(tmp, matrix=m, verts=tmp.verts)
    _copy_tmp_into_bm(tmp, bm, mi=mi, smooth=smooth)
    tmp.free()


def _bm_lathe(
    bm: bmesh.types.BMesh,
    profile: Sequence[Tuple[float, float]],
    loc: Tuple[float, float, float],
    *,
    seg: int = 24,
    mi: int = 0,
    rot: Tuple[float, float, float] = (0.0, 0.0, 0.0),
    smooth: bool = True,
    cap_bottom: bool = True,
    cap_top: bool = True,
    xform: Optional[Matrix] = None,
) -> None:
    """Revolve a ``(radius, z)`` profile around local Z to create turned props."""
    tmp = bmesh.new()
    rings: List[List[bmesh.types.BMVert]] = []
    for rad, z in profile:
        r_safe = max(1e-4, rad)
        ring = [
            tmp.verts.new((r_safe * math.cos(2.0 * math.pi * k / seg), r_safe * math.sin(2.0 * math.pi * k / seg), z))
            for k in range(seg)
        ]
        rings.append(ring)
    for i in range(len(rings) - 1):
        r_a, r_b = rings[i], rings[i + 1]
        for k in range(seg):
            kn = (k + 1) % seg
            try:
                tmp.faces.new((r_a[k], r_a[kn], r_b[kn], r_b[k]))
            except ValueError:
                pass
    if cap_bottom and len(rings) > 0:
        try:
            tmp.faces.new(list(reversed(rings[0])))
        except ValueError:
            pass
    if cap_top and len(rings) > 0:
        try:
            tmp.faces.new(rings[-1])
        except ValueError:
            pass
    bmesh.ops.recalc_face_normals(tmp, faces=tmp.faces)
    m = _xform_mat(loc, rot)
    if xform is not None:
        m = xform @ m
    bmesh.ops.transform(tmp, matrix=m, verts=tmp.verts)
    _copy_tmp_into_bm(tmp, bm, mi=mi, smooth=smooth)
    tmp.free()


def _bm_tube(
    bm: bmesh.types.BMesh,
    points: Sequence[Tuple[float, float, float]],
    radius: float,
    *,
    seg: int = 10,
    mi: int = 0,
    smooth: bool = True,
    cap: bool = True,
    xform: Optional[Matrix] = None,
) -> None:
    """Sweep a circular tube along a 3D polyline (for chains, cables, rails, veins)."""
    if len(points) < 2:
        return
    tmp = bmesh.new()
    pts = [Vector(p) for p in points]
    rings: List[List[bmesh.types.BMVert]] = []
    for idx, p in enumerate(pts):
        if idx == 0:
            tangent = (pts[1] - pts[0]).normalized()
        elif idx == len(pts) - 1:
            tangent = (pts[-1] - pts[-2]).normalized()
        else:
            tangent = (pts[idx + 1] - pts[idx - 1]).normalized()
        if tangent.length < 1e-6:
            tangent = Vector((0.0, 0.0, 1.0))
        ref = Vector((0.0, 0.0, 1.0)) if abs(tangent.z) < 0.92 else Vector((1.0, 0.0, 0.0))
        side = tangent.cross(ref).normalized()
        up = side.cross(tangent).normalized()
        ring = []
        for k in range(seg):
            ang = 2.0 * math.pi * k / seg
            offset = (side * math.cos(ang) + up * math.sin(ang)) * radius
            ring.append(tmp.verts.new(p + offset))
        rings.append(ring)
    for i in range(len(rings) - 1):
        ra, rb = rings[i], rings[i + 1]
        for k in range(seg):
            kn = (k + 1) % seg
            try:
                tmp.faces.new((ra[k], ra[kn], rb[kn], rb[k]))
            except ValueError:
                pass
    if cap:
        try:
            tmp.faces.new(list(reversed(rings[0])))
        except ValueError:
            pass
        try:
            tmp.faces.new(rings[-1])
        except ValueError:
            pass
    bmesh.ops.recalc_face_normals(tmp, faces=tmp.faces)
    if xform is not None:
        bmesh.ops.transform(tmp, matrix=xform, verts=tmp.verts)
    _copy_tmp_into_bm(tmp, bm, mi=mi, smooth=smooth)
    tmp.free()


def _copy_tmp_into_bm(tmp: bmesh.types.BMesh, dst: bmesh.types.BMesh, *, mi: int, smooth: bool) -> None:
    v_map: Dict[bmesh.types.BMVert, bmesh.types.BMVert] = {}
    for v in tmp.verts:
        v_map[v] = dst.verts.new(v.co)
    for f in tmp.faces:
        try:
            nf = dst.faces.new([v_map[v] for v in f.verts])
            nf.material_index = mi
            nf.smooth = smooth
        except ValueError:
            pass


def _finalize_mesh(
    col: bpy.types.Collection,
    name: str,
    bm: bmesh.types.BMesh,
    materials: Sequence[bpy.types.Material],
) -> bpy.types.Object:
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for m in materials:
        mesh.materials.append(m)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    return obj


# ---------------------------------------------------------------------------
# Stage 1: Polar Mining Pit
# ---------------------------------------------------------------------------


def build_polar_mining_pit(style: str = "arcane", collection: Optional[bpy.types.Collection] = None) -> bpy.types.Collection:
    """Industrial steel deck, hazard stripes, miniature ore transport truck, gantry crane & telemetry console."""
    col = collection or _ensure_collection("Stage_polar_mining_pit")

    m_steel = _style_mat(style, "PMP_Steel", (0.048, 0.062, 0.078), accent_color=(0.085, 0.105, 0.130), metallic=0.72, roughness=0.42, bump_scale=30.0)
    m_deck = _style_mat(style, "PMP_Deck", (0.024, 0.032, 0.042), accent_color=(0.045, 0.056, 0.070), metallic=0.35, roughness=0.58, bump_scale=22.0)
    m_yellow = _style_mat(style, "PMP_Hazard_Yellow", (0.58, 0.36, 0.025), accent_color=(0.76, 0.50, 0.055), metallic=0.08, roughness=0.44, brush_scale=24.0)
    m_charcoal = _style_mat(style, "PMP_Hazard_Dark", (0.015, 0.017, 0.020), accent_color=(0.028, 0.032, 0.038), metallic=0.15, roughness=0.55)
    m_frost = _style_mat(style, "PMP_Frost", (0.42, 0.54, 0.64), accent_color=(0.64, 0.76, 0.86), metallic=0.0, roughness=0.36, coat=0.35)
    m_rubber = _style_mat(style, "PMP_Rubber", (0.016, 0.018, 0.022), metallic=0.0, roughness=0.78)
    m_glass = _style_mat(style, "PMP_Cab_Glass", (0.04, 0.14, 0.22), metallic=0.25, roughness=0.08, coat=0.9)
    m_cyan_scr = _telemetry_screen_mat(style, "PMP_Telemetry_Screen")
    m_amber = _emissive_mat(style, "PMP_Beacon_Amber", (1.00, 0.54, 0.10), strength=5.4)
    m_headlight = _emissive_mat(style, "PMP_Truck_LED", (0.88, 0.96, 1.00), strength=4.8)
    m_ore = _style_mat(style, "PMP_Cryo_Ore", (0.09, 0.28, 0.38), accent_color=(0.24, 0.56, 0.68), metallic=0.45, roughness=0.24, coat=0.6)

    mats = [m_steel, m_deck, m_yellow, m_charcoal, m_frost, m_rubber, m_glass, m_cyan_scr, m_amber, m_headlight, m_ore]
    bm = bmesh.new()

    # 1. Heavy industrial steel base slab & flush turntable landing socket (Z <= 0.0)
    _bm_box(bm, (0.0, -0.01, -0.042), (1.76, 0.85, 0.084), mi=1, bevel=0.008)
    # Recessed riveted landing pad frame right at Z=0.0 (top strictly flush at 0.0)
    _bm_box(bm, (0.0, 0.0, -0.004), (0.55, 0.47, 0.008), mi=0, bevel=0.002)
    # 4 heavy corner deck clamp brackets just outside clearance zone (|X|>=0.285, |Y|>=0.245)
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            _bm_box(bm, (sx * 0.305, sy * 0.258, 0.006), (0.048, 0.036, 0.012), mi=2, bevel=0.002)
            _bm_cyl(bm, (sx * 0.312, sy * 0.264, 0.014), 0.005, 0.005, 0.006, seg=8, mi=0, smooth=False)

    # 2. Alternating hazard-stripe curbs along front apron (Y=-0.30) and rear cliff edge (Y=+0.365)
    stripe_w = 0.058
    for idx in range(-13, 14):
        sx = idx * stripe_w
        if abs(sx) > 0.78:
            continue
        smi = 2 if (idx % 2 == 0) else 3
        # Low front apron hazard strip (Z <= 0.007m, never blocks turntable plaque)
        _bm_box(bm, (sx, -0.315, 0.003), (stripe_w - 0.003, 0.038, 0.006), mi=smi, bevel=0.001)
        # Rear cliff warning curb (Y <= +0.395m)
        _bm_box(bm, (sx, 0.375, 0.005), (stripe_w - 0.003, 0.044, 0.010), mi=smi, bevel=0.0015)

    # Rear safety railing posts along mining pit cliff (strictly Y <= +0.415m; low in center for backdrop)
    for rx in (-0.72, -0.52, -0.34, -0.14, 0.14, 0.34, 0.52, 0.72):
        h_post = 0.048 if abs(rx) < 0.26 else 0.078
        _bm_box(bm, (rx, 0.405, h_post * 0.5), (0.016, 0.016, h_post), mi=0, bevel=0.002)
        if abs(rx) >= 0.30:
            _bm_box(bm, (rx, 0.405, h_post + 0.005), (0.012, 0.012, 0.009), mi=8)
    _bm_box(bm, (-0.53, 0.405, 0.070), (0.40, 0.010, 0.010), mi=2, bevel=0.002)
    _bm_box(bm, (0.53, 0.405, 0.070), (0.40, 0.010, 0.010), mi=2, bevel=0.002)
    _bm_box(bm, (0.0, 0.405, 0.042), (0.68, 0.009, 0.008), mi=0, bevel=0.0015)

    # Recessed grating plates & faceted crystalline frost clusters on outer wings
    for sx in (-0.56, 0.56):
        for gy in (-0.18, 0.0, 0.18):
            _bm_box(bm, (sx, gy, 0.002), (0.34, 0.14, 0.004), mi=0, bevel=0.001)
    for fx, fy, fr in ((-0.68, 0.28, 0.036), (-0.34, 0.31, 0.026), (0.64, -0.27, 0.032), (0.35, 0.32, 0.024)):
        _bm_sphere(bm, (fx, fy, 0.004), fr, u_seg=7, v_seg=4, scale=(1.15, 0.85, 0.28), mi=10, smooth=False)

    # 3. Left Wing: Miniature Heavy Gantry Crane (framed with clean top headroom!)
    gx_l, gx_r = -0.60, -0.35
    gy_f, gy_b = 0.02, 0.28
    gh = 0.285
    for gx in (gx_l, gx_r):
        # Bolted bogie base beam
        _bm_box(bm, (gx, (gy_f + gy_b) * 0.5, 0.016), (0.044, 0.30, 0.032), mi=0, bevel=0.003)
        # Twin angled A-frame tower legs
        for gy_leg, tilt in ((gy_f, -0.22), (gy_b, 0.22)):
            _bm_box(bm, (gx, gy_leg + (0.032 if tilt < 0 else -0.032), gh * 0.5), (0.021, 0.021, gh), mi=2, bevel=0.002, rot=(tilt, 0.0, 0.0))
        # Horizontal truss struts
        for hz, span in ((0.10, 0.19), (0.19, 0.12)):
            _bm_box(bm, (gx, (gy_f + gy_b) * 0.5, hz), (0.014, span, 0.014), mi=0, bevel=0.001)
    # Overhead bridge girder spanning left-to-right of gantry bay
    gy_mid = (gy_f + gy_b) * 0.5
    _bm_box(bm, ((gx_l + gx_r) * 0.5, gy_mid, gh + 0.014), (0.33, 0.052, 0.032), mi=2, bevel=0.003)
    _bm_box(bm, ((gx_l + gx_r) * 0.5, gy_mid, gh + 0.034), (0.30, 0.020, 0.010), mi=0, bevel=0.002)
    # Crane trolley & suspended cryo-ore cargo crate
    tx = -0.46
    _bm_box(bm, (tx, gy_mid, gh - 0.010), (0.068, 0.064, 0.026), mi=3, bevel=0.003)
    for dy_c in (-0.016, 0.016):
        _bm_cyl(bm, (tx, gy_mid + dy_c, 0.195), 0.0022, 0.0022, 0.145, seg=8, mi=0)
    # Cargo crate suspended at Z=0.105
    _bm_box(bm, (tx, gy_mid, 0.105), (0.084, 0.062, 0.048), mi=0, bevel=0.004)
    _bm_box(bm, (tx, gy_mid, 0.105), (0.088, 0.013, 0.052), mi=2, bevel=0.002)
    # Rotary amber warning beacon atop gantry
    _bm_cyl(bm, (-0.36, gy_mid, gh + 0.046), 0.011, 0.009, 0.016, seg=14, mi=8)

    # Heavy steel cable winch drum + canisters on left front (-0.42, -0.17)
    _bm_cyl(bm, (-0.42, -0.18, 0.034), 0.032, 0.032, 0.056, seg=18, mi=3, rot=(0.0, math.pi * 0.5, 0.35))
    for dx_f in (-0.028, 0.028):
        _bm_cyl(bm, (-0.42 + dx_f * math.cos(0.35), -0.18 - dx_f * math.sin(0.35), 0.034), 0.044, 0.044, 0.007, seg=20, mi=2, rot=(0.0, math.pi * 0.5, 0.35))
    for cx, cy in ((-0.54, -0.16), (-0.58, -0.22)):
        _bm_cyl(bm, (cx, cy, 0.028), 0.018, 0.018, 0.056, seg=14, mi=0, bevel=0.002)
        _bm_cyl(bm, (cx, cy, 0.044), 0.019, 0.019, 0.007, seg=14, mi=2)

    # 4. Right Front: Miniature Heavy 6-Wheel Ore Transport Truck (+0.46, -0.12)
    truck_xf = _xform_mat((0.465, -0.115, 0.0), (0.0, 0.0, math.radians(-148.0)))
    # Armored truck chassis & bumper
    _bm_box(bm, (0.0, 0.0, 0.034), (0.096, 0.195, 0.026), mi=3, bevel=0.003, xform=truck_xf)
    _bm_box(bm, (0.0, -0.102, 0.030), (0.104, 0.016, 0.024), mi=0, bevel=0.003, xform=truck_xf)
    # Twin bright LED headlights on front bumper
    for hx in (-0.034, 0.034):
        _bm_box(bm, (hx, -0.111, 0.032), (0.018, 0.006, 0.010), mi=9, xform=truck_xf)
    # 6 chunky treaded mining wheels with hubs
    for wx in (-0.052, 0.052):
        for wy in (-0.068, 0.012, 0.068):
            _bm_cyl(bm, (wx, wy, 0.024), 0.024, 0.024, 0.020, seg=18, mi=5, bevel=0.003, rot=(0.0, math.pi * 0.5, 0.0), xform=truck_xf)
            _bm_cyl(bm, (wx * 1.05, wy, 0.024), 0.011, 0.011, 0.016, seg=12, mi=2, rot=(0.0, math.pi * 0.5, 0.0), xform=truck_xf)
    # Armored forward cab & sloped tinted windshield
    _bm_box(bm, (0.0, -0.056, 0.066), (0.088, 0.064, 0.044), mi=2, bevel=0.005, xform=truck_xf)
    _bm_box(bm, (0.0, -0.088, 0.070), (0.072, 0.010, 0.024), mi=6, bevel=0.001, rot=(0.18, 0.0, 0.0), xform=truck_xf)
    _bm_cyl(bm, (0.0, -0.054, 0.094), 0.008, 0.007, 0.012, seg=12, mi=8, xform=truck_xf)
    # Ribbed heavy dump bed loaded with faceted cryo-ore chunks
    bed_xf = truck_xf @ _xform_mat((0.0, 0.036, 0.068), (math.radians(-6.0), 0.0, 0.0))
    _bm_box(bm, (0.0, 0.0, 0.0), (0.104, 0.118, 0.044), mi=2, bevel=0.004, xform=bed_xf)
    for rib_y in (-0.042, 0.0, 0.042):
        _bm_box(bm, (0.0, rib_y, 0.002), (0.110, 0.010, 0.046), mi=0, bevel=0.0015, xform=bed_xf)
    for ox, oy, oz, orad in ((-0.022, -0.015, 0.028, 0.022), (0.018, 0.012, 0.032, 0.025), (-0.004, 0.024, 0.025, 0.020), (0.024, -0.022, 0.024, 0.018)):
        _bm_sphere(bm, (ox, oy, oz), orad, u_seg=6, v_seg=5, scale=(1.2, 0.9, 0.8), mi=10, smooth=False, xform=bed_xf)

    # 5. Right Rear: Arctic Telemetry Console & Pressurized Cryo Tank (+0.48, +0.23)
    con_xf = _xform_mat((0.46, 0.21, 0.0), (0.0, 0.0, math.radians(-26.0)))
    _bm_box(bm, (0.0, 0.0, 0.052), (0.145, 0.072, 0.104), mi=0, bevel=0.005, xform=con_xf)
    # Sloped control desk & glowing dual telemetry display hood
    _bm_box(bm, (0.0, -0.018, 0.112), (0.140, 0.064, 0.022), mi=3, bevel=0.003, rot=(0.35, 0.0, 0.0), xform=con_xf)
    _bm_box(bm, (0.0, 0.016, 0.152), (0.136, 0.026, 0.074), mi=0, bevel=0.004, rot=(-0.22, 0.0, 0.0), xform=con_xf)
    _bm_box(bm, (0.0, 0.002, 0.152), (0.118, 0.006, 0.056), mi=7, rot=(-0.22, 0.0, 0.0), xform=con_xf)
    # Telemetry antenna mast
    _bm_cyl(bm, (0.056, 0.022, 0.235), 0.003, 0.0015, 0.12, seg=8, mi=0, xform=con_xf)
    _bm_sphere(bm, (0.056, 0.022, 0.296), 0.006, mi=8, xform=con_xf)

    # Horizontal pressurized cryo-tank behind right console (staying strictly Y <= 0.365)
    _bm_cyl(bm, (0.61, 0.28, 0.064), 0.044, 0.044, 0.16, seg=20, mi=4, bevel=0.004, rot=(0.0, math.pi * 0.5, 0.22))
    for rx_t in (0.56, 0.66):
        _bm_cyl(bm, (rx_t, 0.28 - (rx_t - 0.61) * 0.22, 0.064), 0.048, 0.048, 0.010, seg=20, mi=0, rot=(0.0, math.pi * 0.5, 0.22))
        _bm_box(bm, (rx_t, 0.28 - (rx_t - 0.61) * 0.22, 0.020), (0.018, 0.072, 0.040), mi=3, bevel=0.002)

    _finalize_mesh(col, "STG_polar_mining_pit_Mesh", bm, mats)
    _add_stage_light(col, "STG_PMP_TelemetryGlow", (0.44, 0.16, 0.17), energy=2.4, color=(0.24, 0.86, 1.00), radius=0.04)
    _add_stage_light(col, "STG_PMP_BeaconWarm", (-0.36, 0.15, 0.41), energy=2.2, color=(1.00, 0.58, 0.16), radius=0.03)
    return col


# ---------------------------------------------------------------------------
# Stage 2: Rain Tram Alley
# ---------------------------------------------------------------------------


def build_rain_tram_alley(style: str = "arcane", collection: Optional[bpy.types.Collection] = None) -> bpy.types.Collection:
    """Wet cobblestone street, sunken twin steel tram rails, glowing vintage streetlamp, retro storefront canopy & rain puddles."""
    col = collection or _ensure_collection("Stage_rain_tram_alley")

    m_asphalt = _style_mat(style, "RTA_Wet_Asphalt", (0.016, 0.020, 0.026), accent_color=(0.028, 0.034, 0.044), roughness=0.18, coat=0.72, bump_scale=42.0, bump_strength=0.10)
    m_cobble = _style_mat(style, "RTA_Cobble", (0.026, 0.030, 0.038), accent_color=(0.048, 0.054, 0.066), roughness=0.22, coat=0.65, bump_scale=30.0)
    m_rail = _style_mat(style, "RTA_Tram_Rail", (0.58, 0.62, 0.66), metallic=0.92, roughness=0.20)
    m_iron = _style_mat(style, "RTA_Cast_Iron", (0.022, 0.052, 0.042), accent_color=(0.040, 0.088, 0.072), metallic=0.62, roughness=0.38)
    m_brass = _style_mat(style, "RTA_Brass", (0.76, 0.56, 0.24), metallic=0.90, roughness=0.26)
    m_lamp = _emissive_mat(style, "RTA_Lamp_Amber", (1.00, 0.68, 0.28), strength=7.2)
    m_awning_r = _style_mat(style, "RTA_Awning_Red", (0.34, 0.038, 0.042), accent_color=(0.48, 0.065, 0.068), roughness=0.72)
    m_awning_c = _style_mat(style, "RTA_Awning_Cream", (0.48, 0.42, 0.33), accent_color=(0.60, 0.54, 0.44), roughness=0.76)
    m_wood = _style_mat(style, "RTA_Shop_Wood", (0.065, 0.032, 0.018), accent_color=(0.11, 0.055, 0.032), roughness=0.46)
    m_shop_glow = _emissive_mat(style, "RTA_Window_Warm", (1.00, 0.64, 0.26), strength=3.6)
    m_neon_cyan = _emissive_mat(style, "RTA_Neon_Cyan", (0.18, 0.88, 0.96), strength=4.6)
    m_puddle = _mirror_water_mat(style, "RTA_Puddle", (0.008, 0.012, 0.018))

    mats = [m_asphalt, m_cobble, m_rail, m_iron, m_brass, m_lamp, m_awning_r, m_awning_c, m_wood, m_shop_glow, m_neon_cyan, m_puddle]
    bm = bmesh.new()

    # 1. Wet dark street foundation slab & flush turntable slate pad (Z <= 0.0)
    _bm_box(bm, (0.0, -0.01, -0.042), (1.76, 0.85, 0.084), mi=0, bevel=0.006)
    _bm_box(bm, (0.0, 0.0, -0.003), (0.55, 0.47, 0.006), mi=1, bevel=0.002)

    # 2. Procedural rain-slick cobblestones strictly outside turntable clearance zone
    rng = random.Random(202602)
    for gy_i in range(-7, 8):
        cy = gy_i * 0.052
        if cy < -0.40 or cy > 0.38:
            continue
        row_shift = 0.028 if (gy_i % 2) else 0.0
        for gx_i in range(-12, 13):
            cx = gx_i * 0.064 + row_shift
            if abs(cx) > 0.80:
                continue
            if abs(cx) < CLEARANCE_HALF_X + 0.036 and abs(cy) < CLEARANCE_HALF_Y + 0.030:
                continue
            if (-0.375 < cy < -0.278) or (0.262 < cy < 0.358):
                continue
            jz = rng.uniform(-0.0010, 0.0018)
            _bm_box(
                bm,
                (cx, cy, 0.0008 + jz),
                (0.056, 0.044, 0.007),
                mi=1,
                bevel=0.002,
                rot=(rng.uniform(-0.02, 0.02), rng.uniform(-0.02, 0.02), 0.0),
            )

    # 3. Sunken Twin Steel Tram Rails across front (Y=-0.302, -0.354) & rear (Y=+0.285, +0.338)
    for ry in (-0.302, -0.354, 0.285, 0.338):
        _bm_box(bm, (0.0, ry, 0.0010), (1.68, 0.015, 0.003), mi=3)
        _bm_box(bm, (0.0, ry, 0.0036), (1.68, 0.0065, 0.0042), mi=2, bevel=0.001)
    for tx in (-0.72, -0.58, -0.44, -0.30, 0.30, 0.44, 0.58, 0.72):
        _bm_box(bm, (tx, -0.328, 0.0014), (0.018, 0.070, 0.003), mi=3)
        _bm_box(bm, (tx, 0.311, 0.0014), (0.018, 0.070, 0.003), mi=3)

    # 4. Organic Mirror Rain Puddles catching streetlamp & storefront shimmer (thin & flush)
    for px, py, prx, pry, prot in (
        (-0.42, -0.09, 0.086, 0.058, 0.28),
        (-0.39, 0.17, 0.066, 0.046, -0.35),
        (0.39, -0.12, 0.082, 0.056, -0.22),
        (0.41, 0.14, 0.058, 0.042, 0.40),
    ):
        _bm_sphere(bm, (px, py, 0.0028), 1.0, u_seg=20, v_seg=6, scale=(prx, pry, 0.0005), rot=(0.0, 0.0, prot), mi=11)

    # Raised rear granite sidewalk curbstone (Y in [0.365, 0.415])
    _bm_box(bm, (0.0, 0.392, 0.009), (1.72, 0.046, 0.018), mi=1, bevel=0.003)

    # 5. Left Wing: Ornate Glowing Vintage Cast-Iron Streetlamp (-0.48, +0.12)
    lx, ly = -0.48, 0.12
    lamp_profile = [
        (0.036, 0.000), (0.034, 0.020), (0.025, 0.044), (0.019, 0.068),
        (0.013, 0.084), (0.011, 0.205), (0.016, 0.220), (0.011, 0.236),
        (0.010, 0.282), (0.017, 0.294),
    ]
    _bm_lathe(bm, lamp_profile, (lx, ly, 0.0), seg=12, mi=3, smooth=False)
    # Graceful curved bracket arm reaching gently toward street (clean top headroom!)
    arm_pts = [
        (lx, ly, 0.282),
        (lx + 0.024, ly - 0.006, 0.308),
        (lx + 0.060, ly - 0.012, 0.320),
        (lx + 0.090, ly - 0.016, 0.310),
        (lx + 0.098, ly - 0.018, 0.292),
    ]
    _bm_tube(bm, arm_pts, 0.0052, seg=10, mi=3)
    # Hexagonal brass lantern head + warm glowing bulb core
    hx, hy, hz = lx + 0.098, ly - 0.018, 0.262
    _bm_cyl(bm, (hx, hy, hz + 0.025), 0.032, 0.008, 0.020, seg=6, mi=3, smooth=False)
    _bm_cyl(bm, (hx, hy, hz), 0.018, 0.025, 0.036, seg=6, mi=5, smooth=False)
    _bm_cyl(bm, (hx, hy, hz - 0.021), 0.012, 0.020, 0.009, seg=6, mi=4, smooth=False)
    # 6 slender brass corner ribs around lantern glass
    for k in range(6):
        ang = math.pi * k / 3.0
        _bm_tube(
            bm,
            [(hx + 0.019 * math.cos(ang), hy + 0.019 * math.sin(ang), hz - 0.019),
             (hx + 0.026 * math.cos(ang), hy + 0.026 * math.sin(ang), hz + 0.018)],
            0.0022,
            seg=6,
            mi=4,
        )

    # Cast-iron street bollards + draped iron chain on left front (-0.38..-0.56, -0.20)
    b1 = (-0.38, -0.21, 0.0)
    b2 = (-0.56, -0.18, 0.0)
    for bx, by, _ in (b1, b2):
        _bm_lathe(bm, [(0.018, 0.0), (0.015, 0.02), (0.012, 0.068), (0.016, 0.076), (0.011, 0.088)], (bx, by, 0.0), seg=12, mi=3)
    chain_pts = []
    for k in range(9):
        t = k / 8.0
        cx_c = b1[0] * (1.0 - t) + b2[0] * t
        cy_c = b1[1] * (1.0 - t) + b2[1] * t
        cz_c = 0.072 - 0.022 * math.sin(math.pi * t)
        chain_pts.append((cx_c, cy_c, cz_c))
    _bm_tube(bm, chain_pts, 0.0032, seg=8, mi=4)

    # 6. Right Wing: Retro Corner Storefront & Scalloped Striped Awning angled cleanly toward camera!
    # Local -X is the shopfront window/awning facade; +48 deg CCW around Z turns -X toward (-0.67, -0.74) camera!
    shop_xf = _xform_mat((0.54, 0.21, 0.0), (0.0, 0.0, math.radians(48.0)))
    # Sidewalk step & timber storefront shell (kept cleanly inside Y <= 0.415)
    _bm_box(bm, (0.0, 0.0, 0.008), (0.24, 0.28, 0.016), mi=1, bevel=0.002, xform=shop_xf)
    _bm_box(bm, (0.048, 0.0, 0.138), (0.125, 0.235, 0.262), mi=8, bevel=0.005, xform=shop_xf)
    # Warm glowing shop display window + vertical wood mullions
    _bm_box(bm, (-0.015, 0.0, 0.125), (0.012, 0.185, 0.125), mi=9, xform=shop_xf)
    for my in (-0.060, 0.0, 0.060):
        _bm_box(bm, (-0.021, my, 0.125), (0.012, 0.011, 0.132), mi=8, bevel=0.001, xform=shop_xf)
    _bm_box(bm, (-0.021, 0.0, 0.125), (0.012, 0.194, 0.011), mi=8, bevel=0.001, xform=shop_xf)
    # Striped Crimson & Cream Sloped Storefront Awning Canopy
    for si in range(7):
        ay = -0.090 + si * 0.030
        ami = 6 if (si % 2 == 0) else 7
        _bm_box(bm, (-0.062, ay, 0.205), (0.108, 0.029, 0.012), mi=ami, bevel=0.002, rot=(0.0, math.radians(24.0), 0.0), xform=shop_xf)
        # Scalloped valance fringe
        _bm_box(bm, (-0.110, ay, 0.174), (0.008, 0.028, 0.022), mi=ami, bevel=0.002, xform=shop_xf)
    # Slender wrought-iron awning support brackets
    for by_s in (-0.088, 0.088):
        _bm_tube(bm, [(-0.016, by_s, 0.145), (-0.104, by_s, 0.184)], 0.0032, seg=8, mi=3, xform=shop_xf)
    # Vertical geometric retro neon light-box (zero text glyphs / brand names!)
    _bm_box(bm, (-0.028, -0.122, 0.195), (0.034, 0.020, 0.125), mi=3, bevel=0.003, xform=shop_xf)
    _bm_box(bm, (-0.046, -0.122, 0.195), (0.008, 0.014, 0.105), mi=10, xform=shop_xf)
    # Stacked miniature wooden delivery crate on sidewalk front-right
    _bm_box(bm, (-0.056, -0.102, 0.036), (0.054, 0.054, 0.044), mi=8, bevel=0.003, rot=(0.0, 0.0, 0.18), xform=shop_xf)

    _finalize_mesh(col, "STG_rain_tram_alley_Mesh", bm, mats)
    _add_stage_light(col, "STG_RTA_Streetlamp", (hx, hy, hz - 0.005), energy=4.2, color=(1.00, 0.70, 0.32), radius=0.035)
    _add_stage_light(col, "STG_RTA_ShopWindow", (0.43, 0.12, 0.15), energy=2.6, color=(1.00, 0.62, 0.28), radius=0.05)
    _add_stage_light(col, "STG_RTA_NeonAccent", (0.42, 0.02, 0.22), energy=1.6, color=(0.20, 0.88, 0.98), radius=0.03)
    return col


# ---------------------------------------------------------------------------
# Stage 3: Obsidian Altar
# ---------------------------------------------------------------------------


def build_obsidian_altar(style: str = "arcane", collection: Optional[bpy.types.Collection] = None) -> bpy.types.Collection:
    """Cracked obsidian stone dais inlaid with glowing molten kintsugi gold veins, brass candle stands & gothic stone steps."""
    col = collection or _ensure_collection("Stage_obsidian_altar")

    m_obsidian = _style_mat(style, "OBA_Obsidian", (0.012, 0.014, 0.020), accent_color=(0.026, 0.030, 0.042), metallic=0.12, roughness=0.22, coat=0.55, bump_scale=18.0)
    m_stone = _style_mat(style, "OBA_Gothic_Stone", (0.030, 0.032, 0.040), accent_color=(0.056, 0.060, 0.072), roughness=0.68, bump_scale=24.0, bump_strength=0.14)
    m_gold_metal = _style_mat(style, "OBA_Kintsugi_Gold", (0.86, 0.64, 0.20), accent_color=(0.98, 0.78, 0.34), metallic=0.95, roughness=0.22)
    m_molten = _emissive_mat(style, "OBA_Molten_Vein", (1.00, 0.62, 0.12), strength=3.4)
    m_brass = _style_mat(style, "OBA_Antique_Brass", (0.68, 0.48, 0.18), metallic=0.92, roughness=0.28)
    m_wax = _style_mat(style, "OBA_Beeswax", (0.68, 0.58, 0.42), accent_color=(0.82, 0.72, 0.56), roughness=0.52, coat=0.18)
    m_flame = _emissive_mat(style, "OBA_Candle_Flame", (1.00, 0.54, 0.12), strength=8.5)

    mats = [m_obsidian, m_stone, m_gold_metal, m_molten, m_brass, m_wax, m_flame]
    bm = bmesh.new()

    # 1. Stepped Volcanic Obsidian Dais & Flush Turntable Socket Pad (Z <= 0.0)
    _bm_box(bm, (0.0, -0.01, -0.058), (1.76, 0.85, 0.066), mi=1, bevel=0.006)
    # Dark volcanic stone bed underneath cracked obsidian slabs (only fine veins glow, never full bed!)
    _bm_box(bm, (0.0, 0.04, -0.018), (1.72, 0.74, 0.028), mi=1, bevel=0.004)
    # Flush centered octagonal-feel obsidian turntable landing pad (Z top = 0.000)
    _bm_box(bm, (0.0, 0.0, -0.008), (0.56, 0.48, 0.016), mi=0, bevel=0.004)
    # Subtle inlaid gold trim frame strictly outside clearance box
    for sx in (-0.288, 0.288):
        _bm_box(bm, (sx, 0.0, 0.0015), (0.008, 0.495, 0.004), mi=2, bevel=0.001)
    for sy in (-0.248, 0.248):
        _bm_box(bm, (0.0, sy, 0.0015), (0.584, 0.008, 0.004), mi=2, bevel=0.001)

    # 2. Descending Gothic Stone Steps along front apron (Y in [-0.43, -0.255], Z <= -0.002)
    for idx, (sy, sz, w) in enumerate(((-0.275, -0.010, 1.38), (-0.335, -0.026, 1.54), (-0.395, -0.044, 1.70))):
        _bm_box(bm, (0.0, sy, sz), (w, 0.064, 0.024), mi=1, bevel=0.003)
        # Gold edge wear line on top stair riser
        _bm_box(bm, (0.0, sy - 0.029, sz + 0.010), (w * 0.90, 0.005, 0.003), mi=2)

    # 3. Cracked Obsidian Slabs Surrounding Pad + Glowing Molten Kintsugi Gold Veins
    slab_specs = [
        # Left cracked mosaic blocks (tightly fitted dark obsidian, strictly X <= -0.295)
        (-0.415, -0.125, 0.23, 0.22, 0.02),
        (-0.660, -0.115, 0.24, 0.24, -0.02),
        (-0.420, 0.115, 0.23, 0.22, -0.02),
        (-0.665, 0.125, 0.24, 0.23, 0.03),
        (-0.540, 0.305, 0.48, 0.16, 0.01),
        # Right cracked mosaic blocks (strictly X >= +0.295)
        (0.415, -0.125, 0.23, 0.22, -0.02),
        (0.660, -0.115, 0.24, 0.24, 0.02),
        (0.420, 0.115, 0.23, 0.22, 0.02),
        (0.665, 0.125, 0.24, 0.23, -0.03),
        (0.540, 0.305, 0.48, 0.16, -0.01),
        # Rear stone deck behind clearance (Y in [+0.26, +0.39])
        (-0.145, 0.320, 0.28, 0.13, 0.01),
        (0.145, 0.320, 0.28, 0.13, -0.01),
    ]
    for sx, sy, sw, sd, rot_z in slab_specs:
        _bm_box(bm, (sx, sy, -0.008), (sw, sd, 0.018), mi=0, bevel=0.004, rot=(0.0, 0.0, rot_z))

    # Radiating Molten Kintsugi Gold Lightning Veins (razor-crisp glowing golden cracks!)
    vein_paths = [
        [(-0.29, -0.01, 0.0020), (-0.41, -0.02, 0.0024), (-0.53, 0.01, 0.0024), (-0.66, -0.03, 0.0022), (-0.79, 0.00, 0.0020)],
        [(-0.29, 0.20, 0.0020), (-0.42, 0.23, 0.0024), (-0.56, 0.21, 0.0024), (-0.72, 0.25, 0.0020)],
        [(-0.53, 0.01, 0.0024), (-0.54, -0.13, 0.0022), (-0.56, -0.25, 0.0020)],
        [(-0.29, -0.24, 0.0020), (-0.40, -0.25, 0.0022), (-0.56, -0.25, 0.0020)],
        [(0.29, -0.01, 0.0020), (0.41, -0.03, 0.0024), (0.53, 0.01, 0.0024), (0.66, -0.02, 0.0022), (0.79, 0.01, 0.0020)],
        [(0.29, 0.20, 0.0020), (0.42, 0.23, 0.0024), (0.56, 0.21, 0.0024), (0.72, 0.25, 0.0020)],
        [(0.53, 0.01, 0.0024), (0.54, -0.13, 0.0022), (0.56, -0.25, 0.0020)],
        [(0.29, -0.24, 0.0020), (0.40, -0.25, 0.0022), (0.56, -0.25, 0.0020)],
        [(0.00, 0.255, 0.0020), (0.01, 0.315, 0.0024), (-0.01, 0.380, 0.0020)],
    ]
    for path in vein_paths:
        _bm_tube(bm, path, 0.0038, seg=8, mi=3, smooth=True)
        _bm_tube(bm, [(p[0], p[1], p[2] - 0.0012) for p in path], 0.0068, seg=8, mi=2, smooth=True)

    # 4. Left & Right Gothic Pointed-Arch Stone Buttress Columns + Kintsugi Cracks
    for side in (-1.0, 1.0):
        px, py = side * 0.57, 0.25
        _bm_box(bm, (px, py, 0.022), (0.125, 0.125, 0.044), mi=1, bevel=0.005)
        # Clustered Gothic colonnettes
        _bm_box(bm, (px, py, 0.165), (0.072, 0.072, 0.245), mi=0, bevel=0.006)
        for ox, oy in ((-0.036, -0.036), (0.036, -0.036), (-0.036, 0.036), (0.036, 0.036)):
            _bm_cyl(bm, (px + ox, py + oy, 0.165), 0.016, 0.015, 0.242, seg=12, mi=1)
        # Carved stepped Gothic capital + diagonal kintsugi gold crack across shaft
        _bm_box(bm, (px, py, 0.296), (0.118, 0.118, 0.026), mi=1, bevel=0.005)
        _bm_box(bm, (px, py, 0.318), (0.088, 0.088, 0.018), mi=0, bevel=0.004)
        _bm_tube(
            bm,
            [(px - side * 0.042, py - 0.044, 0.09), (px - side * 0.012, py - 0.044, 0.165), (px + side * 0.036, py - 0.044, 0.245)],
            0.0040,
            seg=8,
            mi=3,
        )

    # 5. Ornate Brass Candelabras & Staggered Pillar Candles (Left & Right Wings)
    def _add_candle(cx: float, cy: float, cz_base: float, height: float, rad: float = 0.012) -> Tuple[float, float, float]:
        _bm_cyl(bm, (cx, cy, cz_base + height * 0.5), rad, rad * 0.94, height, seg=14, mi=5, bevel=0.0015)
        # Teardrop glowing flame
        fz = cz_base + height + 0.014
        _bm_sphere(bm, (cx, cy, fz), 0.0065, u_seg=10, v_seg=8, scale=(0.82, 0.82, 1.85), mi=6)
        return (cx, cy, fz)

    def _add_candelabra(cx: float, cy: float, height: float, yaw: float) -> None:
        xf = _xform_mat((cx, cy, 0.0), (0.0, 0.0, yaw))
        stem = [
            (0.036, 0.000), (0.034, 0.008), (0.020, 0.018), (0.010, 0.036),
            (0.016, 0.056), (0.008, 0.072), (0.008, height - 0.022), (0.022, height - 0.006), (0.024, height),
        ]
        _bm_lathe(bm, stem, (0.0, 0.0, 0.0), seg=16, mi=4, xform=xf)
        # Twin graceful curved candelabra side arms
        for sx in (-1.0, 1.0):
            arm = [
                (0.0, 0.0, height - 0.045),
                (sx * 0.030, 0.0, height - 0.054),
                (sx * 0.054, 0.0, height - 0.030),
                (sx * 0.058, 0.0, height - 0.008),
            ]
            _bm_tube(bm, arm, 0.0036, seg=8, mi=4, xform=xf)
            _bm_cyl(bm, (sx * 0.058, 0.0, height - 0.006), 0.017, 0.019, 0.006, seg=14, mi=4, xform=xf)
            p_world = xf @ Vector((sx * 0.058, 0.0, height - 0.003))
            _add_candle(p_world.x, p_world.y, p_world.z, 0.056, rad=0.009)
        p_mid = xf @ Vector((0.0, 0.0, height))
        _add_candle(p_mid.x, p_mid.y, p_mid.z, 0.072, rad=0.010)

    _add_candelabra(-0.42, 0.08, 0.145, math.radians(24.0))
    _add_candelabra(0.42, 0.09, 0.150, math.radians(-22.0))

    # Foreground low candle clusters on stone plinths
    for cx, cy, ch in ((-0.38, -0.15, 0.052), (-0.44, -0.19, 0.036), (0.37, -0.14, 0.048), (0.44, -0.18, 0.032)):
        _bm_cyl(bm, (cx, cy, 0.005), 0.022, 0.018, 0.010, seg=14, mi=4)
        _add_candle(cx, cy, 0.010, ch, rad=0.012)

    # Rear low Gothic balustrade along cliff edge (Y = +0.395, low center <= 0.068m for open backdrop)
    _bm_box(bm, (0.0, 0.395, 0.012), (1.36, 0.036, 0.024), mi=1, bevel=0.003)
    for bx in (-0.44, -0.26, -0.09, 0.09, 0.26, 0.44):
        bh = 0.044 if abs(bx) < 0.30 else 0.072
        _bm_box(bm, (bx, 0.395, 0.024 + bh * 0.5), (0.022, 0.024, bh), mi=1, bevel=0.003)
    _bm_box(bm, (0.0, 0.395, 0.064), (0.94, 0.030, 0.012), mi=0, bevel=0.003)

    _finalize_mesh(col, "STG_obsidian_altar_Mesh", bm, mats)
    _add_stage_light(col, "STG_OBA_CandleL", (-0.42, 0.06, 0.24), energy=3.4, color=(1.00, 0.62, 0.22), radius=0.04)
    _add_stage_light(col, "STG_OBA_CandleR", (0.42, 0.07, 0.24), energy=3.4, color=(1.00, 0.62, 0.22), radius=0.04)
    _add_stage_light(col, "STG_OBA_VeinGlow", (0.0, -0.18, 0.06), energy=1.5, color=(1.00, 0.72, 0.24), radius=0.08)
    return col


# ---------------------------------------------------------------------------
# Stage 4: Lotus Mirror Pier
# ---------------------------------------------------------------------------


def build_lotus_mirror_pier(style: str = "arcane", collection: Optional[bpy.types.Collection] = None) -> bpy.types.Collection:
    """Dark mirror-water lotus pond, carved timber pavilion railing, stone lanterns & crimson floating petals."""
    col = collection or _ensure_collection("Stage_lotus_mirror_pier")

    m_water = _mirror_water_mat(style, "LMP_Mirror_Water", (0.006, 0.022, 0.026))
    m_bed = _style_mat(style, "LMP_Pond_Bed", (0.006, 0.012, 0.014), roughness=0.88)
    m_timber = _style_mat(style, "LMP_Dark_Cedar", (0.042, 0.018, 0.012), accent_color=(0.076, 0.036, 0.024), roughness=0.38, coat=0.35, bump_scale=28.0)
    m_cinnabar = _style_mat(style, "LMP_Cinnabar_Lacquer", (0.28, 0.032, 0.026), accent_color=(0.44, 0.062, 0.046), roughness=0.32, coat=0.52)
    m_stone = _style_mat(style, "LMP_Moss_Granite", (0.11, 0.13, 0.125), accent_color=(0.18, 0.21, 0.19), roughness=0.76, bump_scale=32.0, bump_strength=0.16)
    m_lantern_glow = _emissive_mat(style, "LMP_Paper_Gold", (1.00, 0.70, 0.30), strength=6.2)
    m_jade_leaf = _style_mat(style, "LMP_Lotus_Leaf", (0.022, 0.125, 0.072), accent_color=(0.052, 0.21, 0.12), roughness=0.42, coat=0.30)
    m_petal = _style_mat(style, "LMP_Crimson_Petal", (0.58, 0.055, 0.088), accent_color=(0.82, 0.14, 0.18), roughness=0.38, coat=0.25)
    m_gold = _style_mat(style, "LMP_Bronze_Cap", (0.72, 0.54, 0.24), metallic=0.88, roughness=0.28)

    mats = [m_water, m_bed, m_timber, m_cinnabar, m_stone, m_lantern_glow, m_jade_leaf, m_petal, m_gold]
    bm = bmesh.new()

    # 1. Deep Pond Basin + Seamless Mirror Water Plane (Z = -0.014)
    _bm_box(bm, (0.0, -0.01, -0.056), (1.76, 0.85, 0.066), mi=1, bevel=0.005)
    _bm_box(bm, (0.0, -0.01, -0.016), (1.74, 0.83, 0.004), mi=0)

    # 2. Cantilevered Dark-Cedar Timber Pier Deck Centered at (0, 0, 0) (Z top = 0.000)
    # 7 beveled timber planks spanning clearance zone with fine plank grooves
    n_planks = 7
    plank_d = 0.476 / n_planks
    for i in range(n_planks):
        py = -0.238 + (i + 0.5) * plank_d
        _bm_box(bm, (0.0, py, -0.0075), (0.566, plank_d - 0.004, 0.015), mi=2, bevel=0.002)
    # Border beams & corner bronze cap pins strictly at Z <= 0.0
    _bm_box(bm, (0.0, -0.244, -0.009), (0.59, 0.018, 0.018), mi=3, bevel=0.002)
    _bm_box(bm, (0.0, 0.244, -0.009), (0.59, 0.018, 0.018), mi=3, bevel=0.002)
    for sx in (-0.288, 0.288):
        _bm_box(bm, (sx, 0.0, -0.009), (0.018, 0.506, 0.018), mi=3, bevel=0.002)
        # Submerged timber pier pilings
        for py_p in (-0.22, 0.22):
            _bm_cyl(bm, (sx, py_p, -0.025), 0.018, 0.018, 0.036, seg=12, mi=2)

    # 3. Carved Timber Pavilion Railing along Rear Rim (Y in [+0.33, +0.405], framing center vista)
    _bm_box(bm, (0.0, 0.382, -0.006), (1.52, 0.068, 0.018), mi=2, bevel=0.003)
    # Left & Right carved vermilion lattice railing sections (open low bridge in center)
    for side in (-1.0, 1.0):
        # Corner newel post & mid post
        for px_n, ph_n in ((side * 0.68, 0.215), (side * 0.34, 0.135)):
            _bm_box(bm, (px_n, 0.382, ph_n * 0.5), (0.030, 0.030, ph_n), mi=3, bevel=0.003)
            # Carved brass lotus finial atop newel post
            _bm_lathe(bm, [(0.019, 0.0), (0.012, 0.012), (0.017, 0.022), (0.004, 0.038)], (px_n, 0.382, ph_n), seg=12, mi=8)
        # Top & bottom horizontal rails
        cx_rail = side * 0.51
        _bm_box(bm, (cx_rail, 0.382, 0.115), (0.34, 0.024, 0.016), mi=3, bevel=0.002)
        _bm_box(bm, (cx_rail, 0.382, 0.032), (0.34, 0.018, 0.014), mi=2, bevel=0.002)
        # Traditional geometric lattice fretwork bars
        for lx_f in (0.40, 0.46, 0.52, 0.58, 0.62):
            _bm_box(bm, (side * lx_f, 0.382, 0.074), (0.008, 0.010, 0.080), mi=3, bevel=0.001)
        _bm_box(bm, (cx_rail, 0.382, 0.074), (0.32, 0.009, 0.008), mi=3)
    # Low central rear pier timber curb (Z <= 0.042m, keeps backdrop wide open!)
    _bm_box(bm, (0.0, 0.382, 0.022), (0.66, 0.020, 0.016), mi=3, bevel=0.002)

    # 4. Sculpted Granite Stone Lanterns (Left Tall Pagoda Lantern + Right Snow-Viewing Lantern)
    def _add_stone_lantern(lx: float, ly: float, scale: float = 1.0, wide_cap: bool = False) -> Tuple[float, float, float]:
        s = scale
        base_z = -0.014
        # Hexagonal stepped stone footing emerging from water
        _bm_cyl(bm, (lx, ly, base_z + 0.016 * s), 0.068 * s, 0.056 * s, 0.032 * s, seg=6, mi=4, bevel=0.003, smooth=False)
        # Tapered shaft
        shaft_h = 0.085 * s if not wide_cap else 0.048 * s
        _bm_cyl(bm, (lx, ly, base_z + 0.032 * s + shaft_h * 0.5), 0.030 * s, 0.024 * s, shaft_h, seg=8, mi=4, smooth=False)
        mid_z = base_z + 0.032 * s + shaft_h
        # Carved lotus middle pedestal
        _bm_cyl(bm, (lx, ly, mid_z + 0.014 * s), 0.036 * s, 0.054 * s, 0.028 * s, seg=6, mi=4, bevel=0.002, smooth=False)
        box_z = mid_z + 0.028 * s
        box_h = 0.068 * s
        # Glowing golden rice-paper firebox core + 6 carved stone corner mullions
        _bm_cyl(bm, (lx, ly, box_z + box_h * 0.5), 0.032 * s, 0.032 * s, box_h * 0.90, seg=6, mi=5, smooth=False)
        for k in range(6):
            ang = math.pi * k / 3.0
            _bm_cyl(bm, (lx + 0.040 * s * math.cos(ang), ly + 0.040 * s * math.sin(ang), box_z + box_h * 0.5), 0.006 * s, 0.006 * s, box_h, seg=6, mi=4, smooth=False)
        roof_z = box_z + box_h
        cap_r = 0.118 * s if wide_cap else 0.095 * s
        # Sweeping pagoda hexagonal stone roof & lotus-bud jewel finial
        _bm_cyl(bm, (lx, ly, roof_z + 0.022 * s), cap_r, 0.036 * s, 0.044 * s, seg=6, mi=4, bevel=0.003, smooth=False)
        _bm_lathe(bm, [(0.026 * s, 0.0), (0.016 * s, 0.016 * s), (0.020 * s, 0.028 * s), (0.003 * s, 0.048 * s)], (lx, ly, roof_z + 0.044 * s), seg=10, mi=4)
        return (lx, ly, box_z + box_h * 0.5)

    fl_l = _add_stone_lantern(-0.50, 0.18, scale=1.08, wide_cap=False)
    fl_r = _add_stone_lantern(0.51, 0.10, scale=0.95, wide_cap=True)

    # 5. Sculpted Cupped Jade Lotus Pads, 2 Layered Blooms & 26 Floating Crimson Petals
    def _add_lotus_pad(px: float, py: float, rad: float, yaw: float) -> None:
        # Cupped circular disc with organic V-notch via lathe ring sector
        seg = 16
        tmp = bmesh.new()
        center_v = tmp.verts.new((0.0, 0.0, -0.001))
        ring_v = []
        for k in range(seg):
            ang = 0.25 + (2.0 * math.pi - 0.42) * (k / float(seg - 1))
            r_mod = rad * (1.0 + 0.06 * math.sin(ang * 5.0))
            ring_v.append(tmp.verts.new((r_mod * math.cos(ang), r_mod * math.sin(ang), 0.0045)))
        for k in range(seg - 1):
            try:
                tmp.faces.new((center_v, ring_v[k], ring_v[k + 1]))
            except ValueError:
                pass
        bmesh.ops.solidify(tmp, geom=list(tmp.faces), thickness=0.0022)
        bmesh.ops.transform(tmp, matrix=_xform_mat((px, py, -0.011), (0.0, 0.0, yaw)), verts=tmp.verts)
        _copy_tmp_into_bm(tmp, bm, mi=6, smooth=True)
        tmp.free()

    def _add_lotus_bloom(bx: float, by: float, scale: float = 1.0) -> None:
        # Multi-ring cupped crimson lotus petals around golden stamen dome
        _bm_sphere(bm, (bx, by, -0.006), 0.008 * scale, scale=(1.0, 1.0, 0.7), mi=8)
        for ring_i, (n_pet, tilt, r_off, p_len) in enumerate(((6, 0.55, 0.010, 0.020), (8, 1.05, 0.015, 0.026))):
            for k in range(n_pet):
                ang = (2.0 * math.pi * k / n_pet) + ring_i * 0.35
                px = bx + r_off * scale * math.cos(ang)
                py = by + r_off * scale * math.sin(ang)
                _bm_sphere(
                    bm,
                    (px, py, -0.004 + (0.004 if ring_i == 0 else 0.001)),
                    0.012 * scale,
                    u_seg=10,
                    v_seg=6,
                    scale=(0.55, p_len / 0.012, 0.22),
                    rot=(tilt, 0.0, ang - math.pi * 0.5),
                    mi=7,
                )

    pads = [
        (-0.37, -0.15, 0.056, 0.4), (-0.48, -0.22, 0.044, 1.8), (-0.60, -0.05, 0.062, 2.5),
        (-0.38, 0.06, 0.046, 4.1), (-0.64, 0.26, 0.052, 0.9), (-0.34, 0.29, 0.042, 3.2),
        (0.39, -0.14, 0.058, 1.2), (0.50, -0.24, 0.046, 3.6), (0.62, -0.06, 0.054, 5.0),
        (0.37, 0.08, 0.044, 2.1), (0.64, 0.24, 0.050, 4.4), (0.34, 0.28, 0.040, 0.6),
    ]
    for px, py, pr, pyaw in pads:
        _add_lotus_pad(px, py, pr, pyaw)
    _add_lotus_bloom(-0.36, -0.14, scale=1.15)
    _add_lotus_bloom(0.41, -0.11, scale=1.05)

    # 26 Curved Floating Crimson Petals drifting on dark mirror water
    rng = random.Random(202604)
    for _ in range(26):
        side = -1.0 if rng.random() < 0.5 else 1.0
        px = side * rng.uniform(0.31, 0.72)
        py = rng.uniform(-0.34, 0.31)
        if abs(px) < CLEARANCE_HALF_X + 0.02 and abs(py) < CLEARANCE_HALF_Y + 0.02:
            continue
        _bm_sphere(
            bm,
            (px, py, -0.0122),
            0.010,
            u_seg=8,
            v_seg=6,
            scale=(rng.uniform(0.55, 0.85), rng.uniform(1.1, 1.6), 0.14),
            rot=(rng.uniform(-0.12, 0.12), rng.uniform(-0.12, 0.12), rng.uniform(0.0, 6.28)),
            mi=7,
        )

    _finalize_mesh(col, "STG_lotus_mirror_pier_Mesh", bm, mats)
    _add_stage_light(col, "STG_LMP_LanternL", fl_l, energy=3.6, color=(1.00, 0.72, 0.34), radius=0.04)
    _add_stage_light(col, "STG_LMP_LanternR", fl_r, energy=3.2, color=(1.00, 0.72, 0.34), radius=0.04)
    return col


# ---------------------------------------------------------------------------
# Stage 5: Opera Velvet Stage
# ---------------------------------------------------------------------------


def build_opera_velvet_stage(style: str = "arcane", collection: Optional[bpy.types.Collection] = None) -> bpy.types.Collection:
    """Curved mahogany theater apron, plush crimson velvet drapes, brass footlights & antique porcelain teacup prop."""
    col = collection or _ensure_collection("Stage_opera_velvet_stage")

    m_mahog = _style_mat(style, "OVS_Mahogany", (0.072, 0.020, 0.012), accent_color=(0.13, 0.042, 0.024), roughness=0.34, coat=0.32, bump_scale=26.0)
    m_pit = _style_mat(style, "OVS_Orchestra_Dark", (0.010, 0.008, 0.010), roughness=0.72)
    m_velvet = _style_mat(style, "OVS_Crimson_Velvet", (0.24, 0.012, 0.020), accent_color=(0.44, 0.028, 0.042), roughness=0.88, brush_scale=14.0)
    m_brass = _style_mat(style, "OVS_Stage_Brass", (0.82, 0.60, 0.24), accent_color=(0.94, 0.74, 0.36), metallic=0.94, roughness=0.22)
    m_bulb = _emissive_mat(style, "OVS_Footlight_Bulb", (1.00, 0.68, 0.30), strength=6.8)
    m_porcelain = _style_mat(style, "OVS_Porcelain", (0.82, 0.80, 0.76), accent_color=(0.94, 0.92, 0.88), roughness=0.14, coat=0.88)
    m_cobalt = _style_mat(style, "OVS_Cobalt_Trim", (0.06, 0.16, 0.42), roughness=0.22, coat=0.75)
    m_tea = _style_mat(style, "OVS_Amber_Tea", (0.28, 0.10, 0.018), roughness=0.04, coat=1.0)
    m_paper = _style_mat(style, "OVS_Playbill_Paper", (0.68, 0.60, 0.46), roughness=0.78)

    mats = [m_mahog, m_pit, m_velvet, m_brass, m_bulb, m_porcelain, m_cobalt, m_tea, m_paper]
    bm = bmesh.new()

    # 1. Seamless Curved Mahogany Proscenium Theater Apron & Flush Turntable Socket (Z <= 0.0)
    _bm_box(bm, (0.0, -0.02, -0.062), (1.76, 0.84, 0.044), mi=1)
    # Single unified curved theater deck (flat rear at Y=+0.412, sweeping elliptic front arc down to Y=-0.415)
    seg_arc = 32
    tmp = bmesh.new()
    top_ring = []
    bot_ring = []
    for k in range(seg_arc + 1):
        ang = math.pi * (k / float(seg_arc))
        ax = -0.84 * math.cos(ang)
        ay = -0.245 - 0.168 * math.sin(ang)
        top_ring.append(tmp.verts.new((ax, ay, 0.0)))
        bot_ring.append(tmp.verts.new((ax, ay, -0.044)))
    back_tr = tmp.verts.new((0.84, 0.412, 0.0))
    back_tl = tmp.verts.new((-0.84, 0.412, 0.0))
    back_br = tmp.verts.new((0.84, 0.412, -0.044))
    back_bl = tmp.verts.new((-0.84, 0.412, -0.044))
    for k in range(seg_arc):
        try:
            tmp.faces.new((bot_ring[k], bot_ring[k + 1], top_ring[k + 1], top_ring[k]))
        except ValueError:
            pass
    # Side & rear vertical walls
    tmp.faces.new((bot_ring[-1], back_br, back_tr, top_ring[-1]))
    tmp.faces.new((back_br, back_bl, back_tl, back_tr))
    tmp.faces.new((back_bl, bot_ring[0], top_ring[0], back_tl))
    # Continuous top and bottom deck caps (ZERO horizontal seam across the mahogany floor!)
    tmp.faces.new(top_ring + [back_tr, back_tl])
    tmp.faces.new(list(reversed(bot_ring)) + [back_bl, back_br])
    bmesh.ops.recalc_face_normals(tmp, faces=tmp.faces)
    _copy_tmp_into_bm(tmp, bm, mi=0, smooth=False)
    tmp.free()

    # Brass inlaid apron edge trim curve (Z = -0.005)
    trim_pts = []
    for k in range(seg_arc + 1):
        ang = math.pi * (k / float(seg_arc))
        trim_pts.append((-0.842 * math.cos(ang), -0.245 - 0.170 * math.sin(ang), -0.005))
    _bm_tube(bm, trim_pts, 0.0055, seg=8, mi=3)

    # 2. Seven Vintage Brass Clam-Shell Theater Footlights Along Curved Front Apron
    for k in range(7):
        ang = math.radians(24.0 + k * 22.0)
        fx = -0.56 * math.cos(ang)
        fy = -0.245 - 0.132 * math.sin(ang)
        yaw = ang - math.pi * 0.5
        f_xf = _xform_mat((fx, fy, 0.0), (0.0, 0.0, yaw))
        _bm_box(bm, (0.0, -0.004, 0.015), (0.046, 0.022, 0.028), mi=3, bevel=0.005, rot=(0.24, 0.0, 0.0), xform=f_xf)
        _bm_sphere(bm, (0.0, 0.009, 0.013), 0.009, scale=(1.2, 0.85, 0.85), mi=4, xform=f_xf)

    # 3. Continuous Silky Pleated Crimson Velvet Proscenium Drapes & Golden Tieback Cords
    def _add_velvet_drape_wing(side: float) -> None:
        # True continuous 3D wavy cloth surface (48 horizontal fold samples x 16 vertical height samples)
        nu, nv = 48, 16
        h_drape = 0.44
        tmp_c = bmesh.new()
        grid: List[List[bmesh.types.BMVert]] = []
        for iv in range(nv + 1):
            t = iv / float(nv)
            z = 0.002 + t * h_drape
            # Graceful theatrical swag: cinched strongly toward outer proscenium at waist t=0.42
            cinch = math.exp(-((t - 0.42) / 0.19) ** 2)
            width_t = 0.31 - 0.11 * cinch
            inner_x = side * (0.40 + 0.085 * cinch - 0.025 * (1.0 - t))
            row_v: List[bmesh.types.BMVert] = []
            for iu in range(nu + 1):
                u = iu / float(nu)
                pleat_amp = 0.026 * (1.0 - 0.45 * cinch)
                pleat = math.sin(u * math.pi * 11.0)
                x = inner_x + side * (u * width_t)
                y = 0.255 + u * 0.095 - 0.024 * (1.0 - t) + pleat_amp * pleat
                # Clamp strictly inside rear cliff limit Y <= 0.40
                y = min(0.398, y)
                row_v.append(tmp_c.verts.new((x, y, z)))
            grid.append(row_v)
        for iv in range(nv):
            for iu in range(nu):
                v00 = grid[iv][iu]
                v10 = grid[iv][iu + 1]
                v11 = grid[iv + 1][iu + 1]
                v01 = grid[iv + 1][iu]
                if side > 0:
                    tmp_c.faces.new((v00, v10, v11, v01))
                else:
                    tmp_c.faces.new((v00, v01, v11, v10))
        bmesh.ops.solidify(tmp_c, geom=list(tmp_c.faces), thickness=0.007)
        bmesh.ops.recalc_face_normals(tmp_c, faces=tmp_c.faces)
        _copy_tmp_into_bm(tmp_c, bm, mi=2, smooth=True)
        tmp_c.free()

        # Braided gold bullion tieback cord & sculpted tassel hugging the cinched curtain waist
        tie_pts = [
            (side * 0.46, 0.260, 0.196),
            (side * 0.48, 0.228, 0.184),
            (side * 0.58, 0.245, 0.188),
            (side * 0.72, 0.315, 0.212),
        ]
        _bm_tube(bm, tie_pts, 0.0085, seg=10, mi=3)
        _bm_lathe(bm, [(0.006, 0.0), (0.015, -0.014), (0.010, -0.026), (0.018, -0.056), (0.004, -0.064)], (side * 0.47, 0.232, 0.184), seg=12, mi=3)
        # Gilded proscenium outer pilaster column (strictly Y <= 0.39)
        _bm_box(bm, (side * 0.75, 0.355, 0.22), (0.078, 0.072, 0.44), mi=0, bevel=0.006)
        _bm_box(bm, (side * 0.71, 0.320, 0.22), (0.016, 0.016, 0.43), mi=3, bevel=0.003)

    _add_velvet_drape_wing(-1.0)
    _add_velvet_drape_wing(1.0)

    # 4. Right Front: Antique Porcelain Teacup, Saucer, Gold Spoon & Opera Glasses (+0.40, -0.14)
    tx, ty = 0.40, -0.13
    # Turned bone-porcelain saucer with cobalt & gold rim
    saucer_prof = [(0.026, 0.000), (0.044, 0.004), (0.054, 0.012), (0.050, 0.013), (0.026, 0.004)]
    _bm_lathe(bm, saucer_prof, (tx, ty, 0.0), seg=24, mi=5)
    _bm_cyl(bm, (tx, ty, 0.0125), 0.0545, 0.0545, 0.0022, seg=24, mi=3)
    # Fluted antique teacup + amber tea meniscus + curved gold handle
    cup_prof = [(0.018, 0.004), (0.021, 0.012), (0.032, 0.034), (0.036, 0.048), (0.033, 0.049), (0.028, 0.032), (0.016, 0.010)]
    _bm_lathe(bm, cup_prof, (tx, ty, 0.0), seg=24, mi=5)
    _bm_cyl(bm, (tx, ty, 0.0475), 0.0365, 0.0365, 0.0026, seg=24, mi=3)
    _bm_cyl(bm, (tx, ty, 0.037), 0.032, 0.032, 0.004, seg=24, mi=6)
    _bm_cyl(bm, (tx, ty, 0.040), 0.0295, 0.0295, 0.002, seg=20, mi=7)
    # Teacup curved ear handle
    handle_pts = [
        (tx + 0.032, ty, 0.042),
        (tx + 0.048, ty, 0.044),
        (tx + 0.052, ty, 0.030),
        (tx + 0.044, ty, 0.018),
        (tx + 0.024, ty, 0.016),
    ]
    _bm_tube(bm, handle_pts, 0.0032, seg=8, mi=3)
    # Miniature gold teaspoon resting across saucer edge
    _bm_tube(bm, [(tx - 0.048, ty - 0.024, 0.014), (tx + 0.028, ty - 0.042, 0.014)], 0.0020, seg=8, mi=3)
    _bm_sphere(bm, (tx + 0.032, ty - 0.043, 0.0135), 0.007, scale=(1.4, 0.85, 0.30), mi=3)

    # Vintage Brass & Porcelain Opera Glasses (+0.54, -0.20)
    og_xf = _xform_mat((0.535, -0.195, 0.0), (0.0, 0.0, math.radians(-34.0)))
    for ox in (-0.022, 0.022):
        _bm_cyl(bm, (ox, 0.0, 0.018), 0.015, 0.011, 0.048, seg=16, mi=5, rot=(math.pi * 0.5, 0.0, 0.0), xform=og_xf)
        _bm_cyl(bm, (ox, -0.024, 0.018), 0.016, 0.016, 0.008, seg=16, mi=3, rot=(math.pi * 0.5, 0.0, 0.0), xform=og_xf)
        _bm_cyl(bm, (ox, 0.024, 0.018), 0.012, 0.012, 0.008, seg=16, mi=3, rot=(math.pi * 0.5, 0.0, 0.0), xform=og_xf)
    _bm_box(bm, (0.0, 0.006, 0.018), (0.036, 0.010, 0.008), mi=3, bevel=0.002, xform=og_xf)
    _bm_cyl(bm, (0.0, 0.014, 0.018), 0.005, 0.005, 0.014, seg=12, mi=3, rot=(math.pi * 0.5, 0.0, 0.0), xform=og_xf)

    # 5. Left Front: Folded Velvet-Ribbon Playbill Program & Gilded Stage Bell (-0.43, -0.14)
    pb_xf = _xform_mat((-0.44, -0.15, 0.0), (0.0, 0.0, math.radians(24.0)))
    _bm_box(bm, (0.0, 0.0, 0.005), (0.115, 0.148, 0.010), mi=8, bevel=0.002, xform=pb_xf)
    _bm_box(bm, (0.0, 0.0, 0.011), (0.095, 0.128, 0.003), mi=2, bevel=0.001, xform=pb_xf)
    _bm_box(bm, (0.0, 0.0, 0.013), (0.072, 0.006, 0.002), mi=3, xform=pb_xf)
    _bm_lathe(bm, [(0.026, 0.0), (0.024, 0.008), (0.016, 0.022), (0.006, 0.034), (0.010, 0.044), (0.004, 0.052)], (-0.36, -0.02, 0.0), seg=18, mi=3)

    _finalize_mesh(col, "STG_opera_velvet_stage_Mesh", bm, mats)
    _add_stage_light(col, "STG_OVS_FootL", (-0.30, -0.29, 0.045), energy=2.0, color=(1.00, 0.70, 0.34), radius=0.04)
    _add_stage_light(col, "STG_OVS_FootR", (0.30, -0.29, 0.045), energy=2.0, color=(1.00, 0.70, 0.34), radius=0.04)
    return col


# ---------------------------------------------------------------------------
# Stage 6: Mariner Trunk Desk (Flagship 3-Layer Hero Stage!)
# ---------------------------------------------------------------------------


def build_mariner_trunk_desk(style: str = "arcane", collection: Optional[bpy.types.Collection] = None) -> bpy.types.Collection:
    """Vintage brass-riveted steamer trunk tabletop, unfurled parchment sea-chart, brass compass, spyglass & pocket watch."""
    col = collection or _ensure_collection("Stage_mariner_trunk_desk")

    m_leather = _style_mat(style, "MTD_Saddle_Leather", (0.088, 0.036, 0.016), accent_color=(0.15, 0.068, 0.032), roughness=0.48, coat=0.22, bump_scale=34.0, bump_strength=0.12)
    m_oak = _style_mat(style, "MTD_Espresso_Oak", (0.044, 0.020, 0.010), accent_color=(0.080, 0.038, 0.020), roughness=0.40, coat=0.32, bump_scale=24.0)
    m_brass = _style_mat(style, "MTD_Maritime_Brass", (0.80, 0.58, 0.22), accent_color=(0.94, 0.74, 0.34), metallic=0.94, roughness=0.24)
    m_parchment = _parchment_chart_mat(style, "MTD_Sea_Chart")
    m_navy = _style_mat(style, "MTD_Navy_Enamel", (0.022, 0.068, 0.115), accent_color=(0.045, 0.12, 0.19), roughness=0.26, coat=0.65)
    m_ivory = _style_mat(style, "MTD_Dial_Ivory", (0.78, 0.72, 0.58), roughness=0.34)
    m_crimson = _style_mat(style, "MTD_Wax_Crimson", (0.38, 0.032, 0.036), accent_color=(0.54, 0.056, 0.058), roughness=0.36, coat=0.40)
    m_lens = _style_mat(style, "MTD_Optical_Glass", (0.06, 0.22, 0.36), metallic=0.18, roughness=0.04, coat=1.0)
    m_flame = _emissive_mat(style, "MTD_Cabin_Lamp_Glow", (1.00, 0.66, 0.24), strength=7.4)

    mats = [m_leather, m_oak, m_brass, m_parchment, m_navy, m_ivory, m_crimson, m_lens, m_flame]
    bm = bmesh.new()

    # 1. Vintage Brass-Riveted Steamer Trunk Tabletop & Flush Socket Pad (Z <= 0.0)
    _bm_box(bm, (0.0, -0.01, -0.048), (1.76, 0.85, 0.096), mi=0, bevel=0.010)
    # Recessed stitched leather center inlay pad (flush at Z = 0.000)
    _bm_box(bm, (0.0, 0.0, -0.002), (0.556, 0.476, 0.004), mi=1, bevel=0.001)

    # Raised dark espresso oak steamer trunk reinforcement battens (strictly outside clearance box!)
    for bx in (-0.74, -0.32, 0.32, 0.74):
        _bm_box(bm, (bx, -0.01, 0.004), (0.038, 0.82, 0.008), mi=1, bevel=0.002)
        # Rows of domed maritime brass trunk rivets along oak battens
        for ry in (-0.36, -0.24, -0.12, 0.0, 0.12, 0.24, 0.36):
            _bm_sphere(bm, (bx, ry, 0.009), 0.0052, u_seg=10, v_seg=6, scale=(1.0, 1.0, 0.65), mi=2)
    # Front & rear horizontal oak trunk slats (Z <= 0.008, Y in [-0.40, -0.36] & [+0.36, +0.40])
    for sy in (-0.382, 0.382):
        _bm_box(bm, (0.0, sy, 0.004), (1.72, 0.036, 0.008), mi=1, bevel=0.002)
        for rx in (-0.64, -0.46, -0.18, 0.0, 0.18, 0.46, 0.64):
            _bm_sphere(bm, (rx, sy, 0.009), 0.0052, u_seg=10, v_seg=6, scale=(1.0, 1.0, 0.65), mi=2)

    # Heavy Embossed Brass Corner Protector Brackets & Front Trunk Lock Clasps
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            cx = sx * 0.855
            cy = -0.402 if sy < 0 else 0.386
            _bm_box(bm, (cx, cy, -0.012), (0.068, 0.060, 0.038), mi=2, bevel=0.004)
    # Twin front brass trunk lock hasps below Z=0 (front fascia at Y=-0.435)
    for lx in (-0.28, 0.28):
        _bm_box(bm, (lx, -0.436, -0.034), (0.056, 0.014, 0.058), mi=2, bevel=0.003)
        _bm_cyl(bm, (lx, -0.444, -0.036), 0.008, 0.008, 0.008, seg=12, mi=1, rot=(math.pi * 0.5, 0.0, 0.0))
    # Rear brass trunk hinges & subtle corner desk gallery rails (strictly Y <= 0.418)
    for hx in (-0.54, 0.0, 0.54):
        _bm_cyl(bm, (hx, 0.408, 0.006), 0.009, 0.009, 0.068, seg=14, mi=2, rot=(0.0, math.pi * 0.5, 0.0))
    for side in (-1.0, 1.0):
        for px_g in (0.38, 0.54, 0.70):
            _bm_cyl(bm, (side * px_g, 0.395, 0.028), 0.005, 0.004, 0.044, seg=10, mi=2)
        _bm_tube(bm, [(side * 0.38, 0.395, 0.048), (side * 0.70, 0.395, 0.048)], 0.0042, seg=8, mi=2)

    # 2. Left Wing: Unfurled Antique Parchment Sea-Chart, Brass Compass & Open Pocket Watch
    # Gently undulating sea-chart sheet (X in [-0.66, -0.32], Y in [-0.26, +0.26])
    tmp = bmesh.new()
    nx, ny = 10, 12
    grid_v = []
    for iy in range(ny + 1):
        row = []
        ty = iy / float(ny)
        py = -0.24 + ty * 0.48
        for ix in range(nx + 1):
            tx = ix / float(nx)
            px = -0.64 + tx * 0.32
            # Natural gentle wave + slight upturned scroll curl at left edge
            curl = 0.016 * ((1.0 - tx) ** 2.6)
            wave = 0.0035 * math.sin(tx * math.pi * 2.0 + ty * 2.4)
            pz = 0.0095 + wave + curl
            row.append(tmp.verts.new((px, py, pz)))
        grid_v.append(row)
    for iy in range(ny):
        for ix in range(nx):
            tmp.faces.new((grid_v[iy][ix], grid_v[iy][ix + 1], grid_v[iy + 1][ix + 1], grid_v[iy + 1][ix]))
    bmesh.ops.solidify(tmp, geom=list(tmp.faces), thickness=0.0022)
    bmesh.ops.recalc_face_normals(tmp, faces=tmp.faces)
    _copy_tmp_into_bm(tmp, bm, mi=3, smooth=True)
    tmp.free()

    # Tightly rolled parchment scroll edge along outer left side of chart + crimson wax seal ribbon
    _bm_cyl(bm, (-0.645, 0.0, 0.028), 0.020, 0.020, 0.49, seg=18, mi=3, rot=(math.pi * 0.5, 0.0, 0.04))
    _bm_cyl(bm, (-0.645, 0.0, 0.028), 0.0215, 0.0215, 0.022, seg=18, mi=6, rot=(math.pi * 0.5, 0.0, 0.04))
    # Sculpted crimson wax seal stamp holding down rear corner of chart
    _bm_cyl(bm, (-0.38, 0.19, 0.014), 0.018, 0.016, 0.006, seg=16, mi=6, bevel=0.0015)

    # Precision Brass Mariner's Gimbal Compass cleanly framed in #27 Hero Camera at (-0.43, +0.08)
    cx_c, cy_c, cz_c = -0.43, 0.085, 0.013
    _bm_cyl(bm, (cx_c, cy_c, cz_c + 0.010), 0.048, 0.045, 0.018, seg=28, mi=2, bevel=0.003)
    # Recessed navy-and-ivory compass card
    _bm_cyl(bm, (cx_c, cy_c, cz_c + 0.016), 0.039, 0.039, 0.004, seg=24, mi=5)
    _bm_cyl(bm, (cx_c, cy_c, cz_c + 0.018), 0.011, 0.011, 0.003, seg=16, mi=4)
    # Compass needle (crimson north arrow + brass south tail)
    _bm_box(bm, (cx_c + 0.008, cy_c + 0.011, cz_c + 0.021), (0.0055, 0.030, 0.0025), mi=6, rot=(0.0, 0.0, -0.58))
    _bm_box(bm, (cx_c - 0.008, cy_c - 0.011, cz_c + 0.021), (0.0055, 0.030, 0.0025), mi=2, rot=(0.0, 0.0, -0.58))
    # Hinged brass compass lid propped open at 105°
    lid_xf = _xform_mat((cx_c - 0.040, cy_c + 0.020, cz_c + 0.019), (0.0, math.radians(-102.0), math.radians(-26.0)))
    _bm_cyl(bm, (0.042, 0.0, 0.0), 0.045, 0.043, 0.007, seg=24, mi=2, bevel=0.002, xform=lid_xf)

    # Open Brass Pocket Watch & Coiled Fob Chain cleanly inside #27 Hero frame at (-0.39, -0.095)
    wx, wy, wz = -0.39, -0.095, 0.012
    _bm_cyl(bm, (wx, wy, wz + 0.007), 0.030, 0.028, 0.014, seg=24, mi=2, bevel=0.003)
    _bm_cyl(bm, (wx, wy, wz + 0.013), 0.024, 0.024, 0.003, seg=24, mi=5)
    # Watch hands & winding crown
    _bm_box(bm, (wx + 0.004, wy + 0.005, wz + 0.0155), (0.0024, 0.017, 0.0015), mi=4, rot=(0.0, 0.0, -0.45))
    _bm_box(bm, (wx - 0.004, wy + 0.003, wz + 0.0155), (0.0024, 0.011, 0.0015), mi=4, rot=(0.0, 0.0, 1.05))
    _bm_cyl(bm, (wx, wy + 0.032, wz + 0.008), 0.0055, 0.0055, 0.009, seg=12, mi=2, rot=(math.pi * 0.5, 0.0, 0.0))
    # Open hinged pocket-watch lid
    wlid_xf = _xform_mat((wx, wy + 0.028, wz + 0.012), (math.radians(-108.0), 0.0, 0.0))
    _bm_cyl(bm, (0.0, 0.026, 0.0), 0.028, 0.026, 0.005, seg=20, mi=2, bevel=0.0015, xform=wlid_xf)
    # Sinuous brass fob chain trailing gracefully across sea-chart corner
    fob_pts = [
        (wx, wy + 0.036, wz + 0.006),
        (wx + 0.036, wy + 0.038, wz + 0.004),
        (wx + 0.062, wy + 0.010, wz + 0.004),
        (wx + 0.068, wy - 0.036, wz + 0.004),
        (wx + 0.038, wy - 0.068, wz + 0.004),
        (wx + 0.074, wy - 0.088, wz + 0.004),
    ]
    _bm_tube(bm, fob_pts, 0.0032, seg=8, mi=2)

    # 3. Right Wing: Three-Draw Brass Spyglass on Cradle, Leather Captain's Logbook & Cabin Oil Lamp
    # Three-draw collapsible maritime spyglass proudly inside BOTH #27 Hero & wide_stage!
    sg_xf = _xform_mat((0.415, 0.010, 0.042), (math.radians(7.0), 0.0, math.radians(-38.0)))
    # Carved oak desktop cradle pedestals holding spyglass
    for cy_s in (-0.062, 0.062):
        _bm_box(bm, (0.0, cy_s, -0.025), (0.044, 0.017, 0.032), mi=1, bevel=0.003, xform=sg_xf)
    # Objective brass barrel + stitched saddle-leather main grip + 2 telescoping draw tubes
    _bm_cyl(bm, (0.0, -0.104, 0.0), 0.022, 0.020, 0.044, seg=24, mi=2, bevel=0.002, rot=(math.pi * 0.5, 0.0, 0.0), xform=sg_xf)
    _bm_cyl(bm, (0.0, -0.127, 0.0), 0.0185, 0.0185, 0.006, seg=24, mi=7, rot=(math.pi * 0.5, 0.0, 0.0), xform=sg_xf)
    _bm_cyl(bm, (0.0, -0.030, 0.0), 0.021, 0.020, 0.105, seg=24, mi=0, rot=(math.pi * 0.5, 0.0, 0.0), xform=sg_xf)
    for ry_c in (-0.081, 0.021):
        _bm_cyl(bm, (0.0, ry_c, 0.0), 0.0228, 0.0228, 0.009, seg=24, mi=2, rot=(math.pi * 0.5, 0.0, 0.0), xform=sg_xf)
    _bm_cyl(bm, (0.0, 0.062, 0.0), 0.0165, 0.0155, 0.074, seg=22, mi=2, rot=(math.pi * 0.5, 0.0, 0.0), xform=sg_xf)
    _bm_cyl(bm, (0.0, 0.118, 0.0), 0.0128, 0.0118, 0.050, seg=20, mi=2, rot=(math.pi * 0.5, 0.0, 0.0), xform=sg_xf)
    _bm_cyl(bm, (0.0, 0.145, 0.0), 0.0145, 0.0125, 0.009, seg=20, mi=2, rot=(math.pi * 0.5, 0.0, 0.0), xform=sg_xf)

    # Thick Navy-Leather Captain's Logbook & Cabin Lamp cleanly inside #27 Hero (+0.455, +0.23)
    bk_xf = _xform_mat((0.455, 0.235, 0.0), (0.0, 0.0, math.radians(-18.0)))
    _bm_box(bm, (0.0, 0.0, 0.020), (0.172, 0.132, 0.034), mi=4, bevel=0.004, xform=bk_xf)
    _bm_box(bm, (0.006, 0.0, 0.020), (0.160, 0.118, 0.024), mi=5, bevel=0.001, xform=bk_xf)
    for sy_r in (-0.042, -0.014, 0.014, 0.042):
        _bm_box(bm, (-0.086, sy_r, 0.020), (0.008, 0.009, 0.036), mi=2, bevel=0.002, xform=bk_xf)
    for cx_b in (-0.082, 0.082):
        for cy_b in (-0.062, 0.062):
            _bm_box(bm, (cx_b, cy_b, 0.020), (0.017, 0.017, 0.037), mi=2, bevel=0.002, xform=bk_xf)

    # Miniature Glowing Brass Gimballed Cabin Oil-Lamp perched atop the Captain's Logbook!
    lx_m, ly_m, lz_m = 0.450, 0.245, 0.037
    lamp_base = [
        (0.038, 0.000), (0.036, 0.010), (0.026, 0.022), (0.034, 0.036),
        (0.028, 0.048), (0.020, 0.056),
    ]
    _bm_lathe(bm, lamp_base, (lx_m, ly_m, lz_m), seg=20, mi=2)
    # Warm glowing glass oil-lamp chimney + brass vent cap + carry bail
    _bm_lathe(
        bm,
        [(0.020, 0.056), (0.028, 0.084), (0.024, 0.116), (0.018, 0.136)],
        (lx_m, ly_m, lz_m),
        seg=20,
        mi=8,
    )
    _bm_lathe(
        bm,
        [(0.028, 0.136), (0.034, 0.144), (0.020, 0.158), (0.012, 0.168)],
        (lx_m, ly_m, lz_m),
        seg=20,
        mi=2,
    )
    # 4 protective vertical brass lantern guard rods
    for k in range(4):
        ang = math.pi * 0.5 * k + 0.4
        _bm_tube(
            bm,
            [(lx_m + 0.030 * math.cos(ang), ly_m + 0.030 * math.sin(ang), lz_m + 0.052),
             (lx_m + 0.030 * math.cos(ang), ly_m + 0.030 * math.sin(ang), lz_m + 0.140)],
            0.0025,
            seg=8,
            mi=2,
        )

    _finalize_mesh(col, "STG_mariner_trunk_desk_Mesh", bm, mats)
    _add_stage_light(col, "STG_MTD_CabinLamp", (lx_m, ly_m, lz_m + 0.100), energy=4.4, color=(1.00, 0.70, 0.30), radius=0.045)
    return col


# ---------------------------------------------------------------------------
# Public Catalog & Unified Entrypoint
# ---------------------------------------------------------------------------

STAGE_CATALOG: Dict[str, Dict[str, Any]] = {
    "polar_mining_pit": {
        "name": "Polar Mining Pit",
        "summary": "Industrial steel deck, hazard stripes, miniature ore transport truck, gantry crane & telemetry console",
        "default_mood": "cyber_cold",
        "palette": ("#1B232D", "#D89A1C", "#2EE6FF"),
        "builder": build_polar_mining_pit,
    },
    "rain_tram_alley": {
        "name": "Rain Tram Alley",
        "summary": "Wet cobblestone street, sunken twin steel tram rails, glowing vintage streetlamp, retro storefront canopy & rain puddles",
        "default_mood": "crimson_noir",
        "palette": ("#141820", "#7A181E", "#FFAE48"),
        "builder": build_rain_tram_alley,
    },
    "obsidian_altar": {
        "name": "Obsidian Altar",
        "summary": "Cracked obsidian stone dais inlaid with glowing molten kintsugi gold veins, brass candle stands & gothic stone steps",
        "default_mood": "crimson_noir",
        "palette": ("#0D0F14", "#FFB838", "#B0863B"),
        "builder": build_obsidian_altar,
    },
    "lotus_mirror_pier": {
        "name": "Lotus Mirror Pier",
        "summary": "Dark mirror-water lotus pond, carved timber pavilion railing, stone lanterns & crimson floating petals",
        "default_mood": "jade_dawn",
        "palette": ("#061214", "#164432", "#C82230"),
        "builder": build_lotus_mirror_pier,
    },
    "opera_velvet_stage": {
        "name": "Opera Velvet Stage",
        "summary": "Curved mahogany theater apron, plush crimson velvet drapes, brass footlights & antique porcelain teacup prop",
        "default_mood": "warm_gold",
        "palette": ("#2B100C", "#4A0810", "#D4A448"),
        "builder": build_opera_velvet_stage,
    },
    "mariner_trunk_desk": {
        "name": "Mariner Trunk Desk",
        "summary": "Vintage brass-riveted steamer trunk tabletop, unfurled parchment sea-chart, brass compass, spyglass & pocket watch",
        "default_mood": "warm_gold",
        "palette": ("#341C10", "#CE9D44", "#C7B084"),
        "builder": build_mariner_trunk_desk,
    },
}


def build_stage(
    theme: str,
    style: str = "arcane",
    collection: Optional[bpy.types.Collection] = None,
) -> bpy.types.Collection:
    """Build one of the 6 modular foreground stages adhering to the locked 3-layer spatial contract."""
    if theme not in STAGE_CATALOG:
        raise ValueError(f"Unknown stage theme {theme!r}. Choose from: {', '.join(STAGE_CATALOG)}")
    if style not in VALID_STYLES:
        raise ValueError(f"Unknown style {style!r}. Choose from: {', '.join(VALID_STYLES)}")
    builder: Callable[..., bpy.types.Collection] = STAGE_CATALOG[theme]["builder"]
    return builder(style=style, collection=collection)


def verify_stage_bounds(col: bpy.types.Collection) -> Dict[str, Any]:
    """Audit world-space mesh vertices against the locked 3-layer spatial contract."""
    max_y = -1e9
    clearance_violations = 0
    front_blockers = 0
    total_verts = 0
    for obj in col.objects:
        if obj.type != "MESH":
            continue
        mw = obj.matrix_world
        for v in obj.data.vertices:
            total_verts += 1
            co = mw @ v.co
            if co.y > max_y:
                max_y = co.y
            if abs(co.x) < CLEARANCE_HALF_X - 1e-4 and abs(co.y) < CLEARANCE_HALF_Y - 1e-4 and co.z > 0.0012:
                clearance_violations += 1
            if abs(co.x) < 0.265 and co.y < -CLEARANCE_HALF_Y and co.z > 0.045:
                front_blockers += 1
    return {
        "total_verts": total_verts,
        "max_y": round(max_y, 5),
        "clearance_violations": clearance_violations,
        "front_blockers": front_blockers,
        "passed": (max_y <= 0.438 and clearance_violations == 0 and front_blockers == 0),
    }


# ---------------------------------------------------------------------------
# Standalone CLI Entrypoint
# ---------------------------------------------------------------------------


def _parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser(description="Build & optionally render any of 6 procedural 3-layer modular foreground stages.")
    ap.add_argument("--list", action="store_true", help="List all available stage themes and exit.")
    ap.add_argument("--theme", choices=tuple(STAGE_CATALOG.keys()), default="mariner_trunk_desk")
    ap.add_argument("--style", choices=VALID_STYLES, default="arcane")
    ap.add_argument("--mood", type=str, default="", help="Lighting mood override (defaults to theme default).")
    ap.add_argument("--width", type=int, default=1280)
    ap.add_argument("--height", type=int, default=720)
    ap.add_argument("--samples", type=int, default=48)
    ap.add_argument("--out", type=Path, default=None, help="Output .blend path.")
    ap.add_argument("--render", type=Path, default=None, help="Optional preview render PNG path.")
    return ap.parse_args(argv)


def _setup_standalone_scene(scene: bpy.types.Scene, stage_col: bpy.types.Collection, theme: str, style: str, mood: str, width: int, height: int, samples: int) -> None:
    chosen_mood = mood or STAGE_CATALOG[theme]["default_mood"]
    if kit is not None and hasattr(kit, "setup_render"):
        kit.setup_render(scene, style=style, width=width, height=height, samples=samples, device="AUTO")
    else:
        scene.render.engine = "CYCLES"
        scene.cycles.samples = samples
        scene.cycles.use_denoising = True
        scene.render.resolution_x = width
        scene.render.resolution_y = height
        scene.view_settings.view_transform = "AgX"
        try:
            scene.view_settings.look = "AgX - Medium High Contrast"
        except Exception:
            pass

    if kit is not None and hasattr(kit, "setup_locked_camera"):
        kit.setup_locked_camera(scene, mode="wide_stage")
    else:
        cam_col = _ensure_collection("Camera")
        cd = bpy.data.cameras.new("Cam_Stage")
        cd.lens = 35.0
        cd.sensor_width = 36.0
        co = bpy.data.objects.new("Cam_Stage", cd)
        co.location = (-0.025, -0.96, 0.64)
        co.rotation_euler = (math.radians(60.0), 0.0, math.radians(-0.5))
        cam_col.objects.link(co)
        scene.camera = co

    if kit is not None and hasattr(kit, "setup_3layer_lighting"):
        kit.setup_3layer_lighting(scene, mood=chosen_mood, style=style, stage_col=stage_col)
    else:
        lcol = _ensure_collection("Lighting")
        kd = bpy.data.lights.new("Key_Fallback", type="AREA")
        kd.energy = 28.0
        kd.size = 0.65
        ko = bpy.data.objects.new("Key_Fallback", kd)
        ko.location = (-0.55, -0.65, 0.92)
        ko.rotation_euler = (math.radians(48.0), 0.0, math.radians(-35.0))
        lcol.objects.link(ko)


def main() -> int:
    args = _parse_args()
    if args.list:
        for k, meta in STAGE_CATALOG.items():
            print(f"{k:22s} | {meta['name']:20s} | {meta['summary']}")
        return 0

    _clear_scene()
    scene = bpy.context.scene
    stage_col = build_stage(args.theme, style=args.style)
    audit = verify_stage_bounds(stage_col)
    print(f"[stage_pack] theme={args.theme} style={args.style} audit={audit}")
    if not audit["passed"]:
        raise RuntimeError(f"Spatial contract violation in {args.theme}: {audit}")

    _setup_standalone_scene(scene, stage_col, args.theme, args.style, args.mood, args.width, args.height, args.samples)

    if args.out is not None:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(args.out.resolve()))
        print(f"[stage_pack] saved {args.out}")

    if args.render is not None:
        args.render.parent.mkdir(parents=True, exist_ok=True)
        scene.render.filepath = str(args.render.resolve())
        bpy.ops.render.render(write_still=True)
        print(f"[stage_pack] rendered {args.render}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
