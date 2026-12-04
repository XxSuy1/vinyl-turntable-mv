#!/usr/bin/env python3
"""Six 100% procedural backdrop worlds for the 3-Layer Modular Vinyl Scene Kit.

Zero external textures, zero external fonts, and zero copyrighted assets.
Every backdrop obeys the locked 3-layer spatial contract (``1 BU = 1.0 m``, Z-up):

- Strictly positioned at ``Y >= +0.58 m`` behind the foreground stage cliff so
  it never collides with any modular stage (``Y <= +0.42 m``) or turntable.
- Vertical silhouette focal bands are mathematically aligned to the locked
  hero camera frustum (``loc=(-0.025, -0.82, 0.58)``, ``rot=(63 deg, 0, -0.5 deg)``,
  ``35 mm / 36 mm``) while sky cycloramas and towers extend seamlessly for wide
  and close-up framing.
- AgX-calibrated emission & atmospheric depth separation ensure rich saturated
  highlights (zero blown-out white clipping) while keeping the hero turntable
  and platter in top visual hierarchy.

Catalog (``BACKDROP_CATALOG``):
    1. ``frozen_megacity``       — Ice-shrouded ruined towers, twin plasma thruster pillars & orbital ring glow
    2. ``neon_rain_canyon``      — Layered wet tenement canyon, geometric vertical neon light-boxes & bokeh depth
    3. ``gothic_rose_cathedral`` — Soaring pointed stone arches, stained-glass rose medallion & misty colonnade
    4. ``moonlit_ink_pavilion``  — Ink-wash mountain silhouettes, upturned pavilion eaves, cloud ribbons & warm lattices
    5. ``sunset_lighthouse_bay`` — Coastal cliff headland, amber-violet sunset sky, lighthouse beam & paper balloons
    6. ``lantern_cloud_sea``     — Rolling twilight cloud sea & rising golden sky-lantern constellation

Usage:
    blender -b --python backdrop_pack.py -- \\
        --theme sunset_lighthouse_bay --style arcane --out ./backdrop.blend [--render ./preview.png]
"""

from __future__ import annotations

import argparse
import math
import random
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

_THIS_DIR = Path(__file__).resolve().parent
_TEMPLATES_DIR = _THIS_DIR.parent
if str(_TEMPLATES_DIR) not in sys.path:
    sys.path.insert(0, str(_TEMPLATES_DIR))


def _import_stylized_kit():
    try:
        from modular_3layer import stylized_kit  # type: ignore

        return stylized_kit
    except ImportError:
        return None


# ---------------------------------------------------------------------------
# Public Catalog Metadata (usable even outside Blender for CLI listing)
# ---------------------------------------------------------------------------
BACKDROP_MIN_Y = 0.58

BACKDROP_CATALOG: Dict[str, Dict[str, Any]] = {
    "frozen_megacity": {
        "title": "Frozen Megacity",
        "badge": "01 · FROZEN MEGACITY",
        "default_mood": "cyber_cold",
        "summary": "Ice-shrouded ruined megacity towers, twin colossal blue plasma thruster pillars & high-altitude orbital ring glow.",
        "palette": ("#060E1B", "#143A5E", "#2DBBFF"),
    },
    "neon_rain_canyon": {
        "title": "Neon Rain Canyon",
        "badge": "02 · NEON RAIN CANYON",
        "default_mood": "crimson_noir",
        "summary": "Layered rain-veiled city tenements, warm amber & cyan vertical geometric neon light-boxes & bokeh depth towers.",
        "palette": ("#070B17", "#FF6B1A", "#16D9D2"),
    },
    "gothic_rose_cathedral": {
        "title": "Gothic Rose Cathedral",
        "badge": "03 · GOTHIC ROSE CATHEDRAL",
        "default_mood": "crimson_noir",
        "summary": "Soaring pointed gothic arches, illuminated stained-glass rose window medallion & misty colonnade.",
        "palette": ("#080714", "#C91C3B", "#E69B24"),
    },
    "moonlit_ink_pavilion": {
        "title": "Moonlit Ink Pavilion",
        "badge": "04 · MOONLIT INK PAVILION",
        "default_mood": "jade_dawn",
        "summary": "Layered ink-wash mountain silhouettes, upturned pavilion eaves, drifting cloud ribbons & warm glowing lattice windows.",
        "palette": ("#08151C", "#1F4952", "#F5A442"),
    },
    "sunset_lighthouse_bay": {
        "title": "Sunset Lighthouse Bay",
        "badge": "05 · SUNSET LIGHTHOUSE BAY",
        "default_mood": "warm_gold",
        "summary": "Coastal cliff headland, warm amber-violet sunset sky, lighthouse beam & drifting cream paper balloons.",
        "palette": ("#151030", "#E86426", "#FFD175"),
    },
    "lantern_cloud_sea": {
        "title": "Lantern Cloud Sea",
        "badge": "06 · LANTERN CLOUD SEA",
        "default_mood": "warm_gold",
        "summary": "Rolling twilight cloud sea & glowing golden sky-lantern constellation rising into deep indigo sky.",
        "palette": ("#06091C", "#252B58", "#FF9A24"),
    },
}


# ---------------------------------------------------------------------------
# Camera Frustum Math (Locked Hero Camera: loc=(-0.025,-0.82,0.58), rot=63 deg)
# ---------------------------------------------------------------------------
_CAM_Y = -0.82
_CAM_Z = 0.58
_CAM_PITCH_DEG = -27.0
_VFOV_HALF_DEG = math.degrees(math.atan((36.0 * 9.0 / 16.0 * 0.5) / 35.0))  # 16.135 deg
_HFOV_HALF_DEG = math.degrees(math.atan(18.0 / 35.0))  # 27.216 deg


def frustum_z(y: float, frac_y: float = 0.78) -> float:
    """Compute world Z at depth ``y`` projecting to vertical frame fraction ``frac_y``."""
    pitch_deg = _CAM_PITCH_DEG + (frac_y - 0.5) * (2.0 * _VFOV_HALF_DEG)
    return _CAM_Z + (y - _CAM_Y) * math.tan(math.radians(pitch_deg))


def frustum_half_x(y: float) -> float:
    """Approximate half-width in meters visible horizontally at depth ``y``."""
    dist = max(0.5, y - _CAM_Y)
    return dist * math.tan(math.radians(_HFOV_HALF_DEG)) * 1.08


# ---------------------------------------------------------------------------
# Collection, Mesh & Procedural Shader Helpers
# ---------------------------------------------------------------------------
def _ensure_collection(name: str, parent: Optional[bpy.types.Collection] = None) -> bpy.types.Collection:
    kit = _import_stylized_kit()
    if kit is not None and hasattr(kit, "ensure_collection"):
        return kit.ensure_collection(name, parent=parent)
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        target = parent if parent is not None else bpy.context.scene.collection
        target.children.link(col)
    return col


def _link_mesh(
    name: str,
    bm: bmesh.types.BMesh,
    col: bpy.types.Collection,
    mats: Sequence[bpy.types.Material],
    *,
    smooth: bool = False,
    cast_shadow: bool = True,
    loc: Tuple[float, float, float] = (0.0, 0.0, 0.0),
    rot: Tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> bpy.types.Object:
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    if smooth and len(mesh.polygons) > 0:
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    for mat in mats:
        mesh.materials.append(mat)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.rotation_euler = rot
    obj.visible_shadow = cast_shadow
    col.objects.link(obj)
    return obj


def _bm_box(
    bm: bmesh.types.BMesh,
    center: Tuple[float, float, float],
    size: Tuple[float, float, float],
    *,
    rot: Tuple[float, float, float] = (0.0, 0.0, 0.0),
    mat_idx: int = 0,
) -> List[bmesh.types.BMFace]:
    xf = (
        Matrix.Translation(center)
        @ Euler(rot, "XYZ").to_matrix().to_4x4()
        @ Matrix.Diagonal((size[0], size[1], size[2], 1.0))
    )
    res = bmesh.ops.create_cube(bm, size=1.0, matrix=xf)
    verts = set(res["verts"])
    faces = [f for f in bm.faces if all(v in verts for v in f.verts)]
    for f in faces:
        f.material_index = mat_idx
    return faces


def _bm_cyl(
    bm: bmesh.types.BMesh,
    center: Tuple[float, float, float],
    r1: float,
    r2: float,
    depth: float,
    *,
    segments: int = 16,
    rot: Tuple[float, float, float] = (0.0, 0.0, 0.0),
    cap_ends: bool = True,
    mat_idx: int = 0,
) -> List[bmesh.types.BMFace]:
    xf = Matrix.Translation(center) @ Euler(rot, "XYZ").to_matrix().to_4x4()
    res = bmesh.ops.create_cone(
        bm,
        cap_ends=cap_ends,
        cap_tris=False,
        segments=segments,
        radius1=r1,
        radius2=r2,
        depth=depth,
        matrix=xf,
    )
    verts = set(res["verts"])
    faces = [f for f in bm.faces if all(v in verts for v in f.verts)]
    for f in faces:
        f.material_index = mat_idx
    return faces


def _bm_sphere(
    bm: bmesh.types.BMesh,
    center: Tuple[float, float, float],
    radius: float,
    *,
    scale: Tuple[float, float, float] = (1.0, 1.0, 1.0),
    subdivisions: int = 2,
    mat_idx: int = 0,
) -> List[bmesh.types.BMFace]:
    xf = Matrix.Translation(center) @ Matrix.Diagonal((scale[0], scale[1], scale[2], 1.0))
    res = bmesh.ops.create_icosphere(bm, subdivisions=subdivisions, radius=radius, matrix=xf)
    verts = set(res["verts"])
    faces = [f for f in bm.faces if all(v in verts for v in f.verts)]
    for f in faces:
        f.material_index = mat_idx
    return faces


def _bm_tube_curve(
    bm: bmesh.types.BMesh,
    points: Sequence[Vector],
    radius: float,
    *,
    sides: int = 6,
    mat_idx: int = 0,
) -> None:
    if len(points) < 2:
        return
    rings: List[List[bmesh.types.BMVert]] = []
    for idx, pt in enumerate(points):
        if idx == 0:
            tangent = (points[1] - points[0]).normalized()
        elif idx == len(points) - 1:
            tangent = (points[-1] - points[-2]).normalized()
        else:
            tangent = (points[idx + 1] - points[idx - 1]).normalized()
        up = Vector((0.0, 0.0, 1.0)) if abs(tangent.z) < 0.92 else Vector((1.0, 0.0, 0.0))
        side_a = tangent.cross(up).normalized()
        side_b = tangent.cross(side_a).normalized()
        ring = []
        for s in range(sides):
            ang = 2.0 * math.pi * s / sides
            p = pt + (side_a * math.cos(ang) + side_b * math.sin(ang)) * radius
            ring.append(bm.verts.new(p))
        rings.append(ring)
    for r_idx in range(len(rings) - 1):
        r0 = rings[r_idx]
        r1 = rings[r_idx + 1]
        for s in range(sides):
            sn = (s + 1) % sides
            try:
                f = bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
                f.material_index = mat_idx
            except ValueError:
                pass


def _rgba(rgb: Sequence[float]) -> Tuple[float, float, float, float]:
    if len(rgb) == 4:
        return (float(rgb[0]), float(rgb[1]), float(rgb[2]), float(rgb[3]))
    return (float(rgb[0]), float(rgb[1]), float(rgb[2]), 1.0)


def _make_surface_mat(
    name: str,
    style: str,
    base_color: Tuple[float, float, float],
    *,
    accent_color: Optional[Tuple[float, float, float]] = None,
    metallic: float = 0.0,
    roughness: float = 0.65,
    bump_scale: float = 12.0,
    bump_strength: float = 0.08,
) -> bpy.types.Material:
    kit = _import_stylized_kit()
    if kit is not None:
        if style == "arcane" and hasattr(kit, "make_impasto_mat"):
            return kit.make_impasto_mat(
                name,
                base_color,
                accent_color=accent_color,
                metallic=metallic,
                roughness=roughness,
                brush_scale=max(6.0, bump_scale),
            )
        if style == "cel" and hasattr(kit, "make_cel_mat"):
            shadow = accent_color if accent_color is not None else tuple(c * 0.42 for c in base_color)
            rim = tuple(min(1.0, c * 1.45 + 0.08) for c in base_color)
            return kit.make_cel_mat(name, base_color, shadow, rim_color=rim)
        if hasattr(kit, "make_pbr_mat"):
            return kit.make_pbr_mat(
                name,
                base_color,
                metallic=metallic,
                roughness=roughness,
                bump_scale=bump_scale,
                bump_strength=bump_strength,
            )

    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = _rgba(base_color)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_emissive_mat(
    name: str,
    color: Tuple[float, float, float],
    strength: float = 2.5,
    *,
    alpha: float = 1.0,
    additive: bool = False,
) -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = _rgba(color)
    em.inputs["Strength"].default_value = strength

    if alpha >= 0.999 and not additive:
        nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
        return mat

    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    if additive:
        em.inputs["Strength"].default_value = strength * alpha
        add = nt.nodes.new("ShaderNodeAddShader")
        nt.links.new(tr.outputs["BSDF"], add.inputs[0])
        nt.links.new(em.outputs["Emission"], add.inputs[1])
        nt.links.new(add.outputs["Shader"], out.inputs["Surface"])
    else:
        mix = nt.nodes.new("ShaderNodeMixShader")
        mix.inputs["Fac"].default_value = alpha
        nt.links.new(tr.outputs["BSDF"], mix.inputs[1])
        nt.links.new(em.outputs["Emission"], mix.inputs[2])
        nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def _make_radial_glow_mat(
    name: str,
    inner_color: Tuple[float, float, float],
    outer_color: Tuple[float, float, float],
    *,
    strength: float = 2.8,
    falloff_power: float = 2.4,
) -> bpy.types.Material:
    """Soft circular radial glow with zero hard edge (perfect for sun/moon halos)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    em = nt.nodes.new("ShaderNodeEmission")

    tc = nt.nodes.new("ShaderNodeTexCoord")
    # Generated coords on a cylinder/quad span [0,1] -> map to [-1, 1]
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Location"].default_value = (-1.0, -1.0, -1.0)
    mp.inputs["Scale"].default_value = (2.0, 2.0, 2.0)
    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])

    grad = nt.nodes.new("ShaderNodeTexGradient")
    grad.gradient_type = "QUADRATIC_SPHERE"
    nt.links.new(mp.outputs["Vector"], grad.inputs["Vector"])

    pw = nt.nodes.new("ShaderNodeMath")
    pw.operation = "POWER"
    pw.inputs[1].default_value = falloff_power
    nt.links.new(grad.outputs["Fac"], pw.inputs[0])

    col_mix = nt.nodes.new("ShaderNodeMix")
    col_mix.data_type = "RGBA"
    col_mix.inputs[6].default_value = _rgba(outer_color)
    col_mix.inputs[7].default_value = _rgba(inner_color)
    nt.links.new(pw.outputs["Value"], col_mix.inputs[0])

    mul_str = nt.nodes.new("ShaderNodeMath")
    mul_str.operation = "MULTIPLY"
    mul_str.inputs[1].default_value = strength
    nt.links.new(pw.outputs["Value"], mul_str.inputs[0])

    nt.links.new(col_mix.outputs[2], em.inputs["Color"])
    nt.links.new(mul_str.outputs["Value"], em.inputs["Strength"])

    add = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(tr.outputs["BSDF"], add.inputs[0])
    nt.links.new(em.outputs["Emission"], add.inputs[1])
    nt.links.new(add.outputs["Shader"], out.inputs["Surface"])
    return mat


def _make_soft_beam_mat(
    name: str,
    color: Tuple[float, float, float],
    *,
    strength: float = 2.4,
    edge_power: float = 2.2,
    length_fade_axis: str = "Z",
    fade_invert: bool = False,
) -> bpy.types.Material:
    """Volumetric-feel feathered light beam (zero hard cone edge via Fresnel + axial fade)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = _rgba(color)

    # Edge feather using Layer Weight Facing -> 1 at center, 0 at silhouette rim
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.5
    inv_f = nt.nodes.new("ShaderNodeMath")
    inv_f.operation = "SUBTRACT"
    inv_f.inputs[0].default_value = 1.0
    nt.links.new(lw.outputs["Facing"], inv_f.inputs[1])

    edge_pw = nt.nodes.new("ShaderNodeMath")
    edge_pw.operation = "POWER"
    edge_pw.inputs[1].default_value = edge_power
    nt.links.new(inv_f.outputs["Value"], edge_pw.inputs[0])

    # Axial fade along local generated coordinate
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    ax_ramp = nt.nodes.new("ShaderNodeValToRGB")
    elems = ax_ramp.color_ramp.elements
    if fade_invert:
        elems[0].position = 0.04
        elems[0].color = (0.0, 0.0, 0.0, 1.0)
        elems[-1].position = 0.99
        elems[-1].color = (0.0, 0.0, 0.0, 1.0)
        e1 = elems.new(0.86)
        e1.color = (1.0, 1.0, 1.0, 1.0)
    else:
        elems[0].position = 0.02
        elems[0].color = (0.0, 0.0, 0.0, 1.0)
        elems[-1].position = 0.96
        elems[-1].color = (0.0, 0.0, 0.0, 1.0)
        e1 = elems.new(0.18)
        e1.color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(sep.outputs[length_fade_axis], ax_ramp.inputs["Fac"])

    comb = nt.nodes.new("ShaderNodeMath")
    comb.operation = "MULTIPLY"
    nt.links.new(edge_pw.outputs["Value"], comb.inputs[0])
    nt.links.new(ax_ramp.outputs["Color"], comb.inputs[1])

    str_m = nt.nodes.new("ShaderNodeMath")
    str_m.operation = "MULTIPLY"
    str_m.inputs[1].default_value = strength
    nt.links.new(comb.outputs["Value"], str_m.inputs[0])
    nt.links.new(str_m.outputs["Value"], em.inputs["Strength"])

    add = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(tr.outputs["BSDF"], add.inputs[0])
    nt.links.new(em.outputs["Emission"], add.inputs[1])
    nt.links.new(add.outputs["Shader"], out.inputs["Surface"])
    return mat


def _make_sky_gradient_mat(
    name: str,
    stops: Sequence[Tuple[float, Tuple[float, float, float]]],
    *,
    strength: float = 0.95,
    stars: bool = False,
    wisps_color: Optional[Tuple[float, float, float]] = None,
    wisps_strength: float = 0.22,
) -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = strength

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    elems = ramp.color_ramp.elements
    while len(elems) > 2:
        elems.remove(elems[-1])
    elems[0].position = stops[0][0]
    elems[0].color = _rgba(stops[0][1])
    elems[1].position = stops[-1][0]
    elems[1].color = _rgba(stops[-1][1])
    for pos, col in stops[1:-1]:
        e = elems.new(pos)
        e.color = _rgba(col)
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])

    color_out = ramp.outputs["Color"]

    if wisps_color is not None:
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (1.8, 1.0, 8.5)
        nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 3.4
        noise.inputs["Detail"].default_value = 5.0
        noise.inputs["Roughness"].default_value = 0.58
        nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"])

        wramp = nt.nodes.new("ShaderNodeValToRGB")
        wramp.color_ramp.elements[0].position = 0.52
        wramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
        wramp.color_ramp.elements[1].position = 0.78
        wramp.color_ramp.elements[1].color = (wisps_strength, wisps_strength, wisps_strength, 1.0)
        nt.links.new(noise.outputs["Fac"], wramp.inputs["Fac"])

        mix_w = nt.nodes.new("ShaderNodeMix")
        mix_w.data_type = "RGBA"
        mix_w.blend_type = "MIX"
        mix_w.inputs[7].default_value = _rgba(wisps_color)
        nt.links.new(wramp.outputs["Color"], mix_w.inputs[0])
        nt.links.new(color_out, mix_w.inputs[6])
        color_out = mix_w.outputs[2]

    if stars:
        vor = nt.nodes.new("ShaderNodeTexVoronoi")
        vor.inputs["Scale"].default_value = 145.0
        nt.links.new(tc.outputs["Generated"], vor.inputs["Vector"])
        sramp = nt.nodes.new("ShaderNodeValToRGB")
        sramp.color_ramp.elements[0].position = 0.0
        sramp.color_ramp.elements[0].color = (1.0, 0.94, 0.80, 1.0)
        sramp.color_ramp.elements[1].position = 0.058
        sramp.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
        nt.links.new(vor.outputs["Distance"], sramp.inputs["Fac"])

        zmask = nt.nodes.new("ShaderNodeMapRange")
        zmask.inputs["From Min"].default_value = 0.36
        zmask.inputs["From Max"].default_value = 0.70
        zmask.inputs["To Min"].default_value = 0.0
        zmask.inputs["To Max"].default_value = 0.90
        zmask.clamp = True
        nt.links.new(sep.outputs["Z"], zmask.inputs["Value"])

        mix_s = nt.nodes.new("ShaderNodeMix")
        mix_s.data_type = "RGBA"
        mix_s.blend_type = "ADD"
        nt.links.new(zmask.outputs["Result"], mix_s.inputs[0])
        nt.links.new(color_out, mix_s.inputs[6])
        nt.links.new(sramp.outputs["Color"], mix_s.inputs[7])
        color_out = mix_s.outputs[2]

    nt.links.new(color_out, em.inputs["Color"])
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


def _make_mist_veil_mat(
    name: str,
    color: Tuple[float, float, float],
    density: float = 0.24,
    emission_strength: float = 0.55,
    noise_scale_x: float = 1.6,
    noise_scale_z: float = 6.5,
) -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = _rgba(color)
    em.inputs["Strength"].default_value = emission_strength

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    z_ramp = nt.nodes.new("ShaderNodeValToRGB")
    elems = z_ramp.color_ramp.elements
    elems[0].position = 0.08
    elems[0].color = (0.0, 0.0, 0.0, 1.0)
    elems[-1].position = 0.88
    elems[-1].color = (0.0, 0.0, 0.0, 1.0)
    e_mid = elems.new(0.45)
    e_mid.color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(sep.outputs["Z"], z_ramp.inputs["Fac"])

    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (noise_scale_x, 1.0, noise_scale_z)
    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 3.2
    noise.inputs["Detail"].default_value = 5.0
    noise.inputs["Roughness"].default_value = 0.62
    nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"])

    nr = nt.nodes.new("ShaderNodeMapRange")
    nr.inputs["From Min"].default_value = 0.34
    nr.inputs["From Max"].default_value = 0.78
    nr.clamp = True
    nt.links.new(noise.outputs["Fac"], nr.inputs["Value"])

    mul1 = nt.nodes.new("ShaderNodeMath")
    mul1.operation = "MULTIPLY"
    nt.links.new(z_ramp.outputs["Color"], mul1.inputs[0])
    nt.links.new(nr.outputs["Result"], mul1.inputs[1])

    mul2 = nt.nodes.new("ShaderNodeMath")
    mul2.operation = "MULTIPLY"
    mul2.inputs[1].default_value = density
    nt.links.new(mul1.outputs["Value"], mul2.inputs[0])

    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(mul2.outputs["Value"], mix.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mix.inputs[1])
    nt.links.new(em.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def _make_window_grid_mat(
    name: str,
    wall_color: Tuple[float, float, float],
    lit_color_a: Tuple[float, float, float],
    lit_color_b: Tuple[float, float, float],
    *,
    em_strength: float = 2.0,
    scale_x: float = 8.0,
    scale_z: float = 11.0,
    sparsity: float = 0.60,
) -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = _rgba(wall_color)
    bsdf.inputs["Roughness"].default_value = 0.70
    bsdf.inputs["Metallic"].default_value = 0.14

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (scale_x, scale_x, scale_z)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    # Use X+Y combined with Z via Brick texture on 2D projection so side & front faces both get windows
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(mp.outputs["Vector"], sep.inputs["Vector"])
    add_xy = nt.nodes.new("ShaderNodeMath")
    add_xy.operation = "ADD"
    nt.links.new(sep.outputs["X"], add_xy.inputs[0])
    nt.links.new(sep.outputs["Y"], add_xy.inputs[1])
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(add_xy.outputs["Value"], comb.inputs["X"])
    nt.links.new(sep.outputs["Z"], comb.inputs["Y"])

    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.offset = 0.0
    brick.inputs["Scale"].default_value = 1.0
    brick.inputs["Mortar Size"].default_value = 0.26
    brick.inputs["Mortar Smooth"].default_value = 0.02
    brick.inputs["Brick Width"].default_value = 0.44
    brick.inputs["Row Height"].default_value = 0.42
    brick.inputs["Color1"].default_value = (1.0, 1.0, 1.0, 1.0)
    brick.inputs["Color2"].default_value = (0.0, 0.0, 0.0, 1.0)
    brick.inputs["Mortar"].default_value = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(comb.outputs["Vector"], brick.inputs["Vector"])

    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = 2.3
    vor.inputs["Randomness"].default_value = 0.03
    nt.links.new(comb.outputs["Vector"], vor.inputs["Vector"])

    sep_v = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(vor.outputs["Color"], sep_v.inputs["Color"])

    gt = nt.nodes.new("ShaderNodeMath")
    gt.operation = "GREATER_THAN"
    gt.inputs[1].default_value = sparsity
    nt.links.new(sep_v.outputs["Red"], gt.inputs[0])

    inv = nt.nodes.new("ShaderNodeMath")
    inv.operation = "SUBTRACT"
    inv.inputs[0].default_value = 1.0
    nt.links.new(brick.outputs["Fac"], inv.inputs[1])

    mask = nt.nodes.new("ShaderNodeMath")
    mask.operation = "MULTIPLY"
    nt.links.new(inv.outputs["Value"], mask.inputs[0])
    nt.links.new(gt.outputs["Value"], mask.inputs[1])

    col_mix = nt.nodes.new("ShaderNodeMix")
    col_mix.data_type = "RGBA"
    col_mix.inputs[6].default_value = _rgba(lit_color_a)
    col_mix.inputs[7].default_value = _rgba(lit_color_b)
    nt.links.new(sep_v.outputs["Green"], col_mix.inputs[0])

    em_mul = nt.nodes.new("ShaderNodeMath")
    em_mul.operation = "MULTIPLY"
    em_mul.inputs[1].default_value = em_strength
    nt.links.new(mask.outputs["Value"], em_mul.inputs[0])

    nt.links.new(col_mix.outputs[2], bsdf.inputs["Emission Color"])
    nt.links.new(em_mul.outputs["Value"], bsdf.inputs["Emission Strength"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_stained_glass_rose_mat(name: str) -> bpy.types.Material:
    """AgX-calibrated deep jewel-toned stained-glass rose window shader."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = 1.45

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sub = nt.nodes.new("ShaderNodeVectorMath")
    sub.operation = "SUBTRACT"
    sub.inputs[1].default_value = (0.5, 0.5, 0.5)
    nt.links.new(tc.outputs["Generated"], sub.inputs[0])

    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(sub.outputs["Vector"], sep.inputs["Vector"])

    x2 = nt.nodes.new("ShaderNodeMath")
    x2.operation = "MULTIPLY"
    nt.links.new(sep.outputs["X"], x2.inputs[0])
    nt.links.new(sep.outputs["X"], x2.inputs[1])

    z2 = nt.nodes.new("ShaderNodeMath")
    z2.operation = "MULTIPLY"
    nt.links.new(sep.outputs["Z"], z2.inputs[0])
    nt.links.new(sep.outputs["Z"], z2.inputs[1])

    r2 = nt.nodes.new("ShaderNodeMath")
    r2.operation = "ADD"
    nt.links.new(x2.outputs["Value"], r2.inputs[0])
    nt.links.new(z2.outputs["Value"], r2.inputs[1])

    rad = nt.nodes.new("ShaderNodeMath")
    rad.operation = "SQRT"
    nt.links.new(r2.outputs["Value"], rad.inputs[0])

    ang = nt.nodes.new("ShaderNodeMath")
    ang.operation = "ARCTAN2"
    nt.links.new(sep.outputs["Z"], ang.inputs[0])
    nt.links.new(sep.outputs["X"], ang.inputs[1])

    ang12 = nt.nodes.new("ShaderNodeMath")
    ang12.operation = "MULTIPLY"
    ang12.inputs[1].default_value = 12.0
    nt.links.new(ang.outputs["Value"], ang12.inputs[0])

    cos12 = nt.nodes.new("ShaderNodeMath")
    cos12.operation = "COSINE"
    nt.links.new(ang12.outputs["Value"], cos12.inputs[0])

    r_scale = nt.nodes.new("ShaderNodeMath")
    r_scale.operation = "MULTIPLY"
    r_scale.inputs[1].default_value = 2.0
    nt.links.new(rad.outputs["Value"], r_scale.inputs[0])

    c_scale = nt.nodes.new("ShaderNodeMath")
    c_scale.operation = "MULTIPLY"
    c_scale.inputs[1].default_value = 0.13
    nt.links.new(cos12.outputs["Value"], c_scale.inputs[0])

    pat = nt.nodes.new("ShaderNodeMath")
    pat.operation = "ADD"
    nt.links.new(r_scale.outputs["Value"], pat.inputs[0])
    nt.links.new(c_scale.outputs["Value"], pat.inputs[1])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    elems = ramp.color_ramp.elements
    elems[0].position = 0.05
    elems[0].color = (0.98, 0.56, 0.08, 1.0)  # deep cathedral amber-gold core
    elems[-1].position = 0.94
    elems[-1].color = (0.90, 0.42, 0.06, 1.0)  # outer burnt-gold medallions
    e1 = elems.new(0.30)
    e1.color = (0.76, 0.04, 0.14, 1.0)  # deep stained ruby crimson
    e2 = elems.new(0.56)
    e2.color = (0.04, 0.16, 0.78, 1.0)  # royal cobalt sapphire
    e3 = elems.new(0.76)
    e3.color = (0.42, 0.06, 0.72, 1.0)  # deep amethyst
    nt.links.new(pat.outputs["Value"], ramp.inputs["Fac"])

    lead = nt.nodes.new("ShaderNodeMath")
    lead.operation = "ABSOLUTE"
    nt.links.new(cos12.outputs["Value"], lead.inputs[0])

    lead_mask = nt.nodes.new("ShaderNodeMapRange")
    lead_mask.inputs["From Min"].default_value = 0.06
    lead_mask.inputs["From Max"].default_value = 0.22
    lead_mask.inputs["To Min"].default_value = 0.04
    lead_mask.inputs["To Max"].default_value = 1.0
    lead_mask.clamp = True
    nt.links.new(lead.outputs["Value"], lead_mask.inputs["Value"])

    mul_col = nt.nodes.new("ShaderNodeMix")
    mul_col.data_type = "RGBA"
    mul_col.blend_type = "MULTIPLY"
    mul_col.inputs[0].default_value = 1.0
    nt.links.new(ramp.outputs["Color"], mul_col.inputs[6])
    nt.links.new(lead_mask.outputs["Result"], mul_col.inputs[7])

    nt.links.new(mul_col.outputs[2], em.inputs["Color"])
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


def _make_lantern_glow_mat(name: str, warm_shift: float = 0.0) -> bpy.types.Material:
    """Warm Kongming paper-lantern vertical gradient shader (amber crown -> golden burner)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.78, 0.36, 0.08, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.78

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Normal"], sep.inputs["Vector"])

    # Upward-facing crown faces slightly deeper burnt-orange; downward belly glows warm saffron-gold
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    elems = ramp.color_ramp.elements
    elems[0].position = 0.15
    elems[0].color = (1.0, 0.68 - warm_shift * 0.12, 0.18, 1.0)
    elems[-1].position = 0.90
    elems[-1].color = (0.62, 0.18, 0.02, 1.0)
    e1 = elems.new(0.55)
    e1.color = (0.96, 0.40 - warm_shift * 0.10, 0.05, 1.0)

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = -0.8
    mr.inputs["From Max"].default_value = 0.8
    mr.clamp = True
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"])

    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 1.95
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_cloud_velvet_mat(
    name: str,
    top_color: Tuple[float, float, float],
    under_color: Tuple[float, float, float],
) -> bpy.types.Material:
    """Soft twilight cumulus cloud shader: indigo-violet crests + warm amber underglow."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.92
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.08

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Normal"], sep.inputs["Vector"])

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = -0.35
    mr.inputs["From Max"].default_value = 0.75
    mr.clamp = True
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])

    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs[6].default_value = _rgba(under_color)
    mix.inputs[7].default_value = _rgba(top_color)
    nt.links.new(mr.outputs["Result"], mix.inputs[0])

    nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    nt.links.new(mix.outputs[2], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 0.24
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _build_sky_cyclorama(
    col: bpy.types.Collection,
    name: str,
    mat: bpy.types.Material,
    *,
    y_depth: float = 9.4,
    half_width: float = 9.5,
    z_bot: float = -5.6,
    z_top: float = 2.6,
) -> bpy.types.Object:
    bm = bmesh.new()
    nx, nz = 16, 8
    grid: List[List[bmesh.types.BMVert]] = []
    for iz in range(nz + 1):
        fz = iz / float(nz)
        z = z_bot + fz * (z_top - z_bot)
        row: List[bmesh.types.BMVert] = []
        for ix in range(nx + 1):
            fx = (ix / float(nx)) * 2.0 - 1.0
            x = fx * half_width
            y = y_depth - 1.1 * (fx * fx)
            row.append(bm.verts.new((x, y, z)))
        grid.append(row)
    for iz in range(nz):
        for ix in range(nx):
            f = bm.faces.new((grid[iz][ix], grid[iz][ix + 1], grid[iz + 1][ix + 1], grid[iz + 1][ix]))
            f.material_index = 0
    return _link_mesh(name, bm, col, [mat], smooth=True, cast_shadow=False)


def _build_mist_plane(
    col: bpy.types.Collection,
    name: str,
    mat: bpy.types.Material,
    *,
    y: float,
    half_width: float,
    z_bot: float,
    z_top: float,
) -> bpy.types.Object:
    bm = bmesh.new()
    v0 = bm.verts.new((-half_width, y, z_bot))
    v1 = bm.verts.new((half_width, y, z_bot))
    v2 = bm.verts.new((half_width, y, z_top))
    v3 = bm.verts.new((-half_width, y, z_top))
    bm.faces.new((v0, v1, v2, v3))
    obj = _link_mesh(name, bm, col, [mat], smooth=False, cast_shadow=False)
    obj.visible_glossy = False
    return obj


# ---------------------------------------------------------------------------
# 1. FROZEN MEGACITY
# ---------------------------------------------------------------------------
def _build_frozen_megacity(col: bpy.types.Collection, style: str) -> None:
    rng = random.Random(301)

    mat_sky = _make_sky_gradient_mat(
        "BD_Frozen_Sky",
        [
            (0.00, (0.04, 0.14, 0.24)),
            (0.32, (0.06, 0.20, 0.34)),
            (0.56, (0.03, 0.10, 0.20)),
            (0.78, (0.015, 0.04, 0.095)),
            (1.00, (0.008, 0.018, 0.048)),
        ],
        strength=1.02,
        stars=True,
        wisps_color=(0.12, 0.52, 0.80),
        wisps_strength=0.22,
    )
    _build_sky_cyclorama(col, "BD_Frozen_Cyclorama", mat_sky, y_depth=9.6)

    mat_tower_near = _make_window_grid_mat(
        "BD_Frozen_TowerNear",
        (0.04, 0.07, 0.11),
        (0.14, 0.72, 1.0),
        (1.0, 0.56, 0.16),
        em_strength=2.2,
        scale_x=7.5,
        scale_z=10.5,
        sparsity=0.68,
    )
    mat_tower_far = _make_window_grid_mat(
        "BD_Frozen_TowerFar",
        (0.032, 0.06, 0.10),
        (0.18, 0.68, 0.96),
        (0.88, 0.54, 0.22),
        em_strength=1.5,
        scale_x=5.0,
        scale_z=7.2,
        sparsity=0.76,
    )
    mat_ice = _make_surface_mat(
        "BD_Frozen_IceCap",
        style,
        (0.32, 0.54, 0.72),
        accent_color=(0.14, 0.30, 0.48),
        roughness=0.26,
    )
    mat_steel = _make_surface_mat(
        "BD_Frozen_EngineSteel",
        style,
        (0.075, 0.11, 0.155),
        accent_color=(0.03, 0.05, 0.08),
        metallic=0.68,
        roughness=0.40,
    )
    # Rich saturated cerulean plasma (AgX-safe: crisp blue glow, zero blown-out white hoops!)
    mat_beam_core = _make_soft_beam_mat("BD_Frozen_PlasmaCore", (0.28, 0.84, 1.0), strength=4.2, edge_power=1.6)
    mat_beam_halo = _make_soft_beam_mat("BD_Frozen_PlasmaHalo", (0.04, 0.42, 0.96), strength=2.4, edge_power=2.6)
    mat_shock_ring = _make_emissive_mat("BD_Frozen_ShockRing", (0.14, 0.72, 1.0), strength=2.6, alpha=0.58, additive=True)
    mat_ring_glow = _make_emissive_mat("BD_Frozen_OrbitalRing", (0.18, 0.66, 0.98), strength=1.9, alpha=0.62, additive=True)
    mat_amber_beacon = _make_emissive_mat("BD_Frozen_Beacon", (1.0, 0.45, 0.08), strength=3.6)

    # High-altitude sleek orbital ring arc across upper sky
    bm_ring = bmesh.new()
    ring_y = 7.6
    ring_pts: List[Vector] = []
    for i in range(41):
        t = (i / 40.0) * 2.0 - 1.0
        x = t * 6.0
        fy = 0.84 + 0.09 * math.cos(t * 1.25) - 0.035 * t
        z = frustum_z(ring_y, fy)
        ring_pts.append(Vector((x, ring_y + 0.45 * (t * t), z)))
    _bm_tube_curve(bm_ring, ring_pts, radius=0.022, sides=8, mat_idx=0)
    ring_pts_2 = [p + Vector((0.0, 0.05, 0.06)) for p in ring_pts]
    _bm_tube_curve(bm_ring, ring_pts_2, radius=0.010, sides=6, mat_idx=0)
    _link_mesh("BD_Frozen_OrbitalRingArc", bm_ring, col, [mat_ring_glow], smooth=True, cast_shadow=False)

    # Twin Colossal Planetary Plasma Thruster Pillars
    bm_eng = bmesh.new()
    thrusters = [
        (-1.46, 4.9, 0.67, 0.42),
        (1.54, 5.8, 0.65, 0.48),
    ]
    for idx_t, (tx, ty, base_frac, rad) in enumerate(thrusters):
        z_base = frustum_z(ty, base_frac) - 1.35
        z_mouth = frustum_z(ty, base_frac)
        _bm_cyl(bm_eng, (tx, ty, z_base + 0.65), rad * 1.75, rad * 1.22, 1.35, segments=6, mat_idx=0)
        _bm_cyl(bm_eng, (tx, ty, z_mouth + 0.05), rad * 1.18, rad * 0.96, 0.34, segments=6, mat_idx=0)
        _bm_cyl(bm_eng, (tx, ty, z_mouth - 0.22), rad * 1.48, rad * 1.34, 0.14, segments=6, mat_idx=1)
        for k in range(6):
            ang = k * math.pi / 3.0 + math.pi / 6.0
            fx = tx + math.cos(ang) * rad * 1.32
            fy = ty + math.sin(ang) * rad * 1.32
            _bm_box(
                bm_eng,
                (fx, fy, z_mouth - 0.48),
                (rad * 0.62, rad * 0.20, 1.18),
                rot=(0.0, 0.22, ang),
                mat_idx=0,
            )
        for k in range(3):
            ang = -math.pi * 0.75 + k * 0.45
            _bm_sphere(
                bm_eng,
                (tx + math.cos(ang) * rad * 1.05, ty - abs(math.sin(ang)) * rad * 0.92, z_mouth + 0.18),
                0.032,
                subdivisions=1,
                mat_idx=2,
            )

        # Separate objects per beam cylinder so Generated Z=[0,1] maps cleanly for soft axial fade!
        z_beam_top = frustum_z(ty, 1.24) + 0.75
        beam_h = max(1.8, z_beam_top - z_mouth)
        z_beam_mid = z_mouth + beam_h * 0.5

        bm_c = bmesh.new()
        _bm_cyl(bm_c, (0.0, 0.0, 0.0), rad * 0.24, rad * 0.16, beam_h, segments=18, cap_ends=False, mat_idx=0)
        _link_mesh(f"BD_Frozen_PlasmaCore_{idx_t}", bm_c, col, [mat_beam_core], smooth=True, cast_shadow=False, loc=(tx, ty, z_beam_mid))

        bm_h = bmesh.new()
        _bm_cyl(bm_h, (0.0, 0.0, 0.0), rad * 0.62, rad * 0.44, beam_h, segments=20, cap_ends=False, mat_idx=0)
        _link_mesh(f"BD_Frozen_PlasmaHalo_{idx_t}", bm_h, col, [mat_beam_halo], smooth=True, cast_shadow=False, loc=(tx, ty, z_beam_mid))

        bm_sr = bmesh.new()
        for step in range(4):
            zr = z_mouth + 0.26 + step * 0.36
            sr = rad * (0.64 - step * 0.04)
            pts = [Vector((tx + math.cos(2.0 * math.pi * j / 24.0) * sr, ty + math.sin(2.0 * math.pi * j / 24.0) * sr, zr)) for j in range(25)]
            _bm_tube_curve(bm_sr, pts, radius=0.015, sides=6, mat_idx=0)
        _link_mesh(f"BD_Frozen_ShockRings_{idx_t}", bm_sr, col, [mat_shock_ring], smooth=True, cast_shadow=False)

    _link_mesh("BD_Frozen_ThrusterHousings", bm_eng, col, [mat_steel, mat_ice, mat_amber_beacon], smooth=False)

    # 3 Parallax Rows of Ice-Shrouded Ruined Megacity Towers
    bm_city = bmesh.new()
    rows = [
        (2.15, 9, 0.56, 0.72, 0, (0.20, 0.34)),
        (3.75, 13, 0.61, 0.79, 0, (0.28, 0.52)),
        (6.40, 15, 0.65, 0.83, 1, (0.45, 0.85)),
    ]
    for ry, count, f_lo, f_hi, body_mi, (w_lo, w_hi) in rows:
        hx = frustum_half_x(ry) * 1.12
        for i in range(count):
            t = (i + 0.5) / float(count) * 2.0 - 1.0
            x = t * hx + rng.uniform(-0.12, 0.12)
            center_dip = 0.09 * math.exp(-((x / (hx * 0.42)) ** 2))
            top_frac = rng.uniform(f_lo, f_hi) - center_dip
            z_top = frustum_z(ry, top_frac)
            z_bot = frustum_z(ry, 0.35) - 1.2
            h = max(0.5, z_top - z_bot)
            w = rng.uniform(w_lo, w_hi)
            d = rng.uniform(w_lo * 0.75, w_hi * 0.9)
            y_pos = ry + rng.uniform(-0.22, 0.28)
            _bm_box(bm_city, (x, y_pos, z_bot + h * 0.5), (w, d, h), mat_idx=body_mi)
            if rng.random() > 0.35:
                cw = w * rng.uniform(0.52, 0.76)
                ch = rng.uniform(0.08, 0.24)
                _bm_box(bm_city, (x + rng.uniform(-0.04, 0.04), y_pos, z_top + ch * 0.5), (cw, d * 0.72, ch), mat_idx=body_mi)
                _bm_box(
                    bm_city,
                    (x, y_pos, z_top + ch + 0.018),
                    (cw * 1.04, d * 0.76, 0.036),
                    rot=(0.0, rng.uniform(-0.14, 0.14), 0.0),
                    mat_idx=2,
                )
            else:
                _bm_box(
                    bm_city,
                    (x, y_pos, z_top + 0.02),
                    (w * 1.02, d * 1.02, 0.04),
                    rot=(0.0, rng.uniform(-0.18, 0.18), 0.0),
                    mat_idx=2,
                )
            if rng.random() > 0.55:
                sp_h = rng.uniform(0.14, 0.36)
                _bm_cyl(bm_city, (x, y_pos, z_top + 0.12 + sp_h * 0.5), 0.014, 0.004, sp_h, segments=6, mat_idx=1)

    _link_mesh("BD_Frozen_RuinedSkyline", bm_city, col, [mat_tower_near, mat_tower_far, mat_ice])

    mat_mist_a = _make_mist_veil_mat("BD_Frozen_MistA", (0.14, 0.42, 0.64), density=0.22, emission_strength=0.55)
    mat_mist_b = _make_mist_veil_mat("BD_Frozen_MistB", (0.10, 0.32, 0.52), density=0.26, emission_strength=0.48)
    _build_mist_plane(col, "BD_Frozen_MistNear", mat_mist_a, y=2.9, half_width=3.6, z_bot=frustum_z(2.9, 0.42), z_top=frustum_z(2.9, 0.88))
    _build_mist_plane(col, "BD_Frozen_MistFar", mat_mist_b, y=5.3, half_width=5.4, z_bot=frustum_z(5.3, 0.42), z_top=frustum_z(5.3, 0.92))


# ---------------------------------------------------------------------------
# 2. NEON RAIN CANYON
# ---------------------------------------------------------------------------
def _build_neon_rain_canyon(col: bpy.types.Collection, style: str) -> None:
    rng = random.Random(302)

    mat_sky = _make_sky_gradient_mat(
        "BD_Neon_Sky",
        [
            (0.00, (0.08, 0.05, 0.11)),
            (0.36, (0.09, 0.075, 0.17)),
            (0.62, (0.032, 0.048, 0.11)),
            (1.00, (0.012, 0.018, 0.045)),
        ],
        strength=0.95,
        wisps_color=(0.12, 0.30, 0.42),
        wisps_strength=0.18,
    )
    _build_sky_cyclorama(col, "BD_Neon_Cyclorama", mat_sky, y_depth=9.5)

    mat_wall_a = _make_window_grid_mat(
        "BD_Neon_TenementA",
        (0.038, 0.042, 0.068),
        (1.0, 0.56, 0.16),
        (0.14, 0.84, 0.82),
        em_strength=2.1,
        scale_x=5.6,
        scale_z=7.4,
        sparsity=0.58,
    )
    mat_wall_b = _make_window_grid_mat(
        "BD_Neon_TenementB",
        (0.028, 0.035, 0.058),
        (0.95, 0.42, 0.18),
        (0.22, 0.82, 0.94),
        em_strength=1.7,
        scale_x=4.2,
        scale_z=5.8,
        sparsity=0.64,
    )
    mat_trim = _make_surface_mat(
        "BD_Neon_DarkSteel",
        style,
        (0.045, 0.050, 0.068),
        accent_color=(0.018, 0.022, 0.032),
        metallic=0.58,
        roughness=0.42,
    )
    # Jewel-saturated AgX neon tubes (vivid amber, teal-cyan, magenta-coral — zero white-out!)
    mat_amber = _make_emissive_mat("BD_Neon_Amber", (1.0, 0.36, 0.04), strength=2.9)
    mat_cyan = _make_emissive_mat("BD_Neon_Cyan", (0.02, 0.86, 0.86), strength=2.6)
    mat_coral = _make_emissive_mat("BD_Neon_Coral", (0.96, 0.10, 0.24), strength=2.8)
    mat_bokeh_warm = _make_emissive_mat("BD_Neon_BokehWarm", (1.0, 0.54, 0.12), strength=3.4, alpha=0.65, additive=True)
    mat_bokeh_cool = _make_emissive_mat("BD_Neon_BokehCool", (0.08, 0.82, 0.92), strength=3.2, alpha=0.62, additive=True)

    bm_city = bmesh.new()
    bm_signs = bmesh.new()

    canyon_specs = [
        # (x_side, y, width, depth, top_frac, sign_side, neon_mi, pattern_id)
        (-1.44, 1.85, 0.68, 0.65, 0.98, +1, 1, 0),  # near-left (amber twin bars + diamond)
        (1.48, 1.95, 0.72, 0.68, 0.96, -1, 2, 1),   # near-right (cyan double ring + vertical tube)
        (-1.68, 3.05, 0.92, 0.82, 0.95, +1, 3, 2),  # mid-left (coral chevron stack)
        (1.62, 3.25, 0.88, 0.80, 0.94, -1, 1, 3),   # mid-right (amber vertical shutter grille)
        (-1.12, 4.45, 0.86, 0.78, 0.88, +1, 2, 4),  # inner-left mid (cyan split bars)
        (1.18, 4.65, 0.90, 0.78, 0.89, -1, 3, 0),   # inner-right mid (coral accent box)
        (-2.55, 4.20, 1.05, 0.90, 0.96, 0, 0, 0),
        (2.60, 4.40, 1.05, 0.90, 0.96, 0, 0, 0),
        (-0.58, 6.20, 0.85, 0.75, 0.82, 0, 0, 0),
        (0.55, 6.50, 0.92, 0.78, 0.85, 0, 0, 0),
        (0.02, 7.20, 0.78, 0.70, 0.80, 0, 0, 0),
        (-1.85, 6.40, 1.15, 0.88, 0.90, 0, 0, 0),
        (1.92, 6.60, 1.18, 0.88, 0.91, 0, 0, 0),
    ]
    for idx, (bx, by, bw, bd, top_f, sign_dir, neon_mi, pat_id) in enumerate(canyon_specs):
        z_top = frustum_z(by, top_f)
        z_bot = frustum_z(by, 0.36) - 1.4
        bh = max(0.8, z_top - z_bot)
        wall_mi = 0 if by < 4.8 else 1
        _bm_box(bm_city, (bx, by, z_bot + bh * 0.5), (bw, bd, bh), mat_idx=wall_mi)

        for step in range(4):
            zl = z_top - 0.22 - step * 0.28
            _bm_box(bm_city, (bx, by - bd * 0.51, zl), (bw * 1.04, 0.06, 0.028), mat_idx=2)

        if top_f < 0.94:
            _bm_box(bm_city, (bx - bw * 0.16, by, z_top + 0.09), (bw * 0.36, bd * 0.36, 0.18), mat_idx=2)
            _bm_cyl(bm_city, (bx + bw * 0.18, by, z_top + 0.12), 0.075, 0.075, 0.22, segments=10, mat_idx=2)

        if sign_dir != 0 and neon_mi > 0:
            w_scale = 0.86 + 0.28 * ((idx * 37) % 3) / 2.0
            h_scale = 0.82 + 0.38 * ((idx * 19) % 3) / 2.0
            sign_w = (0.14 + 0.045 * (by / 3.0)) * w_scale
            sign_h = (0.40 + 0.16 * (by / 3.0)) * h_scale
            sx = bx + sign_dir * (bw * 0.5 + sign_w * 0.62)
            sy = by - bd * 0.28
            sz = frustum_z(sy, 0.70 + (idx % 3) * 0.065)

            _bm_box(bm_signs, (sx, sy, sz), (sign_w, 0.045, sign_h), mat_idx=0)
            _bm_box(bm_signs, (sx - sign_dir * sign_w * 0.55, sy, sz + sign_h * 0.34), (sign_w * 0.55, 0.022, 0.022), mat_idx=0)
            _bm_box(bm_signs, (sx - sign_dir * sign_w * 0.55, sy, sz - sign_h * 0.34), (sign_w * 0.55, 0.022, 0.022), mat_idx=0)

            fy_face = sy - 0.028
            bt = 0.013
            # Crisp thin geometric outer border frame
            _bm_box(bm_signs, (sx, fy_face, sz + sign_h * 0.47), (sign_w * 0.94, 0.014, bt), mat_idx=neon_mi)
            _bm_box(bm_signs, (sx, fy_face, sz - sign_h * 0.47), (sign_w * 0.94, 0.014, bt), mat_idx=neon_mi)
            _bm_box(bm_signs, (sx - sign_w * 0.45, fy_face, sz), (bt, 0.014, sign_h * 0.94), mat_idx=neon_mi)
            _bm_box(bm_signs, (sx + sign_w * 0.45, fy_face, sz), (bt, 0.014, sign_h * 0.94), mat_idx=neon_mi)

            alt_mi = 1 if neon_mi == 2 else (2 if neon_mi == 3 else 3)
            if pat_id == 0:
                # Concentric diamond + horizontal accent bars
                _bm_box(bm_signs, (sx, fy_face - 0.004, sz + sign_h * 0.16), (sign_w * 0.42, 0.012, sign_w * 0.42), rot=(0.0, math.pi * 0.25, 0.0), mat_idx=alt_mi)
                _bm_box(bm_signs, (sx, fy_face - 0.004, sz - sign_h * 0.22), (sign_w * 0.60, 0.012, bt), mat_idx=neon_mi)
                _bm_box(bm_signs, (sx, fy_face - 0.004, sz - sign_h * 0.32), (sign_w * 0.38, 0.012, bt), mat_idx=alt_mi)
            elif pat_id == 1:
                # Dual vertical glowing tubes + top ring
                _bm_box(bm_signs, (sx - sign_w * 0.14, fy_face - 0.004, sz - sign_h * 0.06), (bt, 0.012, sign_h * 0.62), mat_idx=neon_mi)
                _bm_box(bm_signs, (sx + sign_w * 0.14, fy_face - 0.004, sz - sign_h * 0.06), (bt, 0.012, sign_h * 0.62), mat_idx=alt_mi)
                r_ring = sign_w * 0.25
                pts = [Vector((sx + math.cos(2.0 * math.pi * j / 16.0) * r_ring, fy_face - 0.005, sz + sign_h * 0.28 + math.sin(2.0 * math.pi * j / 16.0) * r_ring)) for j in range(17)]
                _bm_tube_curve(bm_signs, pts, radius=0.009, sides=6, mat_idx=neon_mi)
            elif pat_id == 2:
                # Stacked glowing chevrons
                for k in range(3):
                    cz = sz - sign_h * 0.22 + k * sign_h * 0.22
                    _bm_box(bm_signs, (sx - sign_w * 0.14, fy_face - 0.004, cz), (sign_w * 0.36, 0.012, bt), rot=(0.0, -0.45, 0.0), mat_idx=neon_mi if k != 1 else alt_mi)
                    _bm_box(bm_signs, (sx + sign_w * 0.14, fy_face - 0.004, cz), (sign_w * 0.36, 0.012, bt), rot=(0.0, 0.45, 0.0), mat_idx=neon_mi if k != 1 else alt_mi)
            elif pat_id == 3:
                # Horizontal shutter louvers
                for k in range(5):
                    bz = sz - sign_h * 0.30 + k * sign_h * 0.15
                    _bm_box(bm_signs, (sx, fy_face - 0.004, bz), (sign_w * 0.62, 0.012, bt * 0.9), mat_idx=neon_mi if k % 2 == 0 else alt_mi)
            else:
                # Split cross-grid neon emblem
                _bm_box(bm_signs, (sx, fy_face - 0.004, sz), (bt, 0.012, sign_h * 0.72), mat_idx=alt_mi)
                _bm_box(bm_signs, (sx, fy_face - 0.004, sz + sign_h * 0.14), (sign_w * 0.64, 0.012, bt), mat_idx=neon_mi)
                _bm_box(bm_signs, (sx, fy_face - 0.004, sz - sign_h * 0.14), (sign_w * 0.64, 0.012, bt), mat_idx=neon_mi)

    for cy_idx, cy in enumerate((2.15, 3.25)):
        z_anchor = frustum_z(cy, 0.87 + cy_idx * 0.03)
        c_pts: List[Vector] = []
        for s in range(17):
            t = (s / 16.0) * 2.0 - 1.0
            cx = t * (1.25 + cy_idx * 0.35)
            sag = -0.14 * (1.0 - t * t)
            c_pts.append(Vector((cx, cy, z_anchor + sag)))
        _bm_tube_curve(bm_city, c_pts, radius=0.008, sides=5, mat_idx=2)

    _link_mesh("BD_Neon_TenementCanyon", bm_city, col, [mat_wall_a, mat_wall_b, mat_trim])
    _link_mesh("BD_Neon_LightBoxes", bm_signs, col, [mat_trim, mat_amber, mat_cyan, mat_coral])

    bm_bokeh = bmesh.new()
    for _ in range(38):
        by = rng.uniform(5.2, 8.2)
        bx = rng.uniform(-frustum_half_x(by) * 0.82, frustum_half_x(by) * 0.82)
        bz = frustum_z(by, rng.uniform(0.56, 0.88))
        br = rng.uniform(0.035, 0.095)
        _bm_sphere(bm_bokeh, (bx, by, bz), br, subdivisions=1, mat_idx=0 if rng.random() < 0.55 else 1)
    _link_mesh("BD_Neon_BokehDepth", bm_bokeh, col, [mat_bokeh_warm, mat_bokeh_cool], smooth=True, cast_shadow=False)

    mat_mist = _make_mist_veil_mat("BD_Neon_RainMist", (0.12, 0.22, 0.32), density=0.22, emission_strength=0.48)
    _build_mist_plane(col, "BD_Neon_MistMid", mat_mist, y=3.9, half_width=4.4, z_bot=frustum_z(3.9, 0.40), z_top=frustum_z(3.9, 0.94))


# ---------------------------------------------------------------------------
# 3. GOTHIC ROSE CATHEDRAL
# ---------------------------------------------------------------------------
def _bm_pointed_arch(
    bm: bmesh.types.BMesh,
    center_x: float,
    y: float,
    z_spring: float,
    span_w: float,
    arch_h: float,
    thickness: float,
    depth: float,
    *,
    mat_idx: int = 0,
) -> None:
    steps = 10
    for side in (-1.0, 1.0):
        pts: List[Vector] = []
        for i in range(steps + 1):
            t = i / float(steps)
            x = center_x + side * (span_w * 0.5) * (1.0 - t) ** 0.78
            z = z_spring + arch_h * math.sin(t * math.pi * 0.5)
            pts.append(Vector((x, y, z)))
        for i in range(steps):
            p0, p1 = pts[i], pts[i + 1]
            mid = (p0 + p1) * 0.5
            seg_v = p1 - p0
            seg_len = seg_v.length
            ang = math.atan2(seg_v.z, seg_v.x)
            _bm_box(
                bm,
                (mid.x, mid.y, mid.z),
                (seg_len * 1.12, depth, thickness),
                rot=(0.0, -ang, 0.0),
                mat_idx=mat_idx,
            )


def _build_gothic_rose_cathedral(col: bpy.types.Collection, style: str) -> None:
    mat_sky = _make_sky_gradient_mat(
        "BD_Gothic_ApseSky",
        [
            (0.00, (0.025, 0.02, 0.055)),
            (0.45, (0.042, 0.032, 0.095)),
            (0.75, (0.022, 0.018, 0.058)),
            (1.00, (0.010, 0.009, 0.028)),
        ],
        strength=0.68,
    )
    _build_sky_cyclorama(col, "BD_Gothic_Cyclorama", mat_sky, y_depth=8.8)

    mat_stone = _make_surface_mat(
        "BD_Gothic_Stone",
        style,
        (0.065, 0.060, 0.085),
        accent_color=(0.024, 0.022, 0.038),
        roughness=0.80,
        bump_scale=16.0,
    )
    mat_gold = _make_surface_mat(
        "BD_Gothic_GiltTrim",
        style,
        (0.74, 0.54, 0.20),
        accent_color=(0.35, 0.24, 0.08),
        metallic=0.84,
        roughness=0.32,
    )
    mat_rose_glass = _make_stained_glass_rose_mat("BD_Gothic_RoseGlass")
    mat_lancet_glass = _make_emissive_mat("BD_Gothic_LancetGlass", (0.06, 0.22, 0.72), strength=1.18)
    mat_sconce = _make_emissive_mat("BD_Gothic_Sconce", (1.0, 0.48, 0.08), strength=3.2)
    mat_ray = _make_soft_beam_mat("BD_Gothic_GodRay", (0.76, 0.36, 0.92), strength=0.72, edge_power=2.6)

    rose_y = 5.45
    rose_z = frustum_z(rose_y, 0.80)
    rose_r = 1.16

    bm_glass = bmesh.new()
    _bm_cyl(
        bm_glass,
        (0.0, rose_y + 0.08, rose_z),
        rose_r * 0.96,
        rose_r * 0.96,
        0.04,
        segments=36,
        rot=(math.pi * 0.5, 0.0, 0.0),
        mat_idx=0,
    )
    _link_mesh("BD_Gothic_RoseGlassDisc", bm_glass, col, [mat_rose_glass], smooth=True, cast_shadow=False)

    bm_arch = bmesh.new()
    for ring_r, tube_r, mi in ((rose_r, 0.085, 0), (rose_r * 0.64, 0.042, 0), (rose_r * 0.28, 0.036, 1)):
        r_pts = [
            Vector((math.cos(2.0 * math.pi * k / 32.0) * ring_r, rose_y, rose_z + math.sin(2.0 * math.pi * k / 32.0) * ring_r))
            for k in range(33)
        ]
        _bm_tube_curve(bm_arch, r_pts, radius=tube_r, sides=8, mat_idx=mi)

    for k in range(12):
        ang = 2.0 * math.pi * k / 12.0
        p_in = Vector((math.cos(ang) * rose_r * 0.26, rose_y, rose_z + math.sin(ang) * rose_r * 0.26))
        p_out = Vector((math.cos(ang) * rose_r * 0.98, rose_y, rose_z + math.sin(ang) * rose_r * 0.98))
        _bm_tube_curve(bm_arch, [p_in, p_out], radius=0.026, sides=6, mat_idx=0)
        ang_mid = ang + math.pi / 12.0
        cx = math.cos(ang_mid) * rose_r * 0.80
        cz = rose_z + math.sin(ang_mid) * rose_r * 0.80
        eye_pts = [
            Vector((cx + math.cos(2.0 * math.pi * j / 12.0) * 0.13, rose_y - 0.01, cz + math.sin(2.0 * math.pi * j / 12.0) * 0.13))
            for j in range(13)
        ]
        _bm_tube_curve(bm_arch, eye_pts, radius=0.018, sides=6, mat_idx=1)

    bm_lancets = bmesh.new()
    for sx in (-2.25, 2.25, -3.55, 3.55):
        lz_bot = frustum_z(rose_y, 0.45) - 0.6
        lz_top = frustum_z(rose_y, 0.87)
        lh = max(1.0, lz_top - lz_bot)
        _bm_box(bm_lancets, (sx, rose_y + 0.12, lz_bot + lh * 0.48), (0.62, 0.04, lh * 0.92), mat_idx=0)
        _bm_box(bm_arch, (sx, rose_y + 0.04, lz_bot + lh * 0.48), (0.055, 0.12, lh), mat_idx=0)
        # Horizontal transoms across each stained-glass lancet
        for tr_f in (0.62, 0.72, 0.80):
            _bm_box(bm_arch, (sx, rose_y + 0.04, frustum_z(rose_y, tr_f)), (0.66, 0.10, 0.045), mat_idx=0)
        _bm_box(bm_arch, (sx - 0.34, rose_y + 0.04, lz_bot + lh * 0.45), (0.09, 0.16, lh), mat_idx=0)
        _bm_box(bm_arch, (sx + 0.34, rose_y + 0.04, lz_bot + lh * 0.45), (0.09, 0.16, lh), mat_idx=0)
        _bm_pointed_arch(bm_arch, sx, rose_y + 0.02, lz_top - 0.36, 0.72, 0.46, 0.085, 0.18, mat_idx=0)
    _link_mesh("BD_Gothic_LancetWindows", bm_lancets, col, [mat_lancet_glass], cast_shadow=False)

    bm_sconces = bmesh.new()
    bays = [
        (2.05, 1.28, 0.86),
        (3.45, 1.82, 0.88),
        (4.85, 2.38, 0.90),
    ]
    for by, half_span, arch_top_f in bays:
        z_spring = frustum_z(by, arch_top_f - 0.14)
        z_bot = frustum_z(by, 0.35) - 1.5
        col_h = max(1.0, z_spring - z_bot)
        for side in (-1.0, 1.0):
            px = side * half_span
            _bm_cyl(bm_arch, (px, by, z_bot + col_h * 0.5), 0.13, 0.12, col_h, segments=12, mat_idx=0)
            for k in range(4):
                ang = k * math.pi * 0.5
                _bm_cyl(
                    bm_arch,
                    (px + math.cos(ang) * 0.11, by + math.sin(ang) * 0.11, z_bot + col_h * 0.5),
                    0.045,
                    0.045,
                    col_h,
                    segments=8,
                    mat_idx=0,
                )
            _bm_cyl(bm_arch, (px, by, z_spring + 0.03), 0.15, 0.21, 0.12, segments=10, mat_idx=1)
            sz = frustum_z(by, 0.70)
            sx_s = px - side * 0.18
            _bm_box(bm_arch, (sx_s, by - 0.04, sz - 0.06), (0.09, 0.06, 0.03), mat_idx=1)
            _bm_cyl(bm_sconces, (sx_s, by - 0.04, sz + 0.02), 0.042, 0.050, 0.11, segments=8, mat_idx=0)

        _bm_pointed_arch(bm_arch, 0.0, by, z_spring, half_span * 2.0, 0.52 + by * 0.14, 0.12, 0.22, mat_idx=0)

    _link_mesh("BD_Gothic_Architecture", bm_arch, col, [mat_stone, mat_gold])
    _link_mesh("BD_Gothic_Sconces", bm_sconces, col, [mat_sconce], cast_shadow=False)

    # Soft feathered diagonal stained-glass shafts
    for idx_r, (rx, ang) in enumerate(((-0.55, 0.24), (0.55, -0.22))):
        bm_r = bmesh.new()
        _bm_cyl(bm_r, (0.0, 0.0, 0.0), 0.44, 0.18, 2.2, segments=16, cap_ends=False, mat_idx=0)
        _link_mesh(
            f"BD_Gothic_LightShaft_{idx_r}",
            bm_r,
            col,
            [mat_ray],
            smooth=True,
            cast_shadow=False,
            loc=(rx, 4.35, frustum_z(4.35, 0.74)),
            rot=(math.radians(52.0), ang, 0.0),
        )

    mat_mist = _make_mist_veil_mat("BD_Gothic_Mist", (0.16, 0.12, 0.30), density=0.18, emission_strength=0.42)
    _build_mist_plane(col, "BD_Gothic_MistNave", mat_mist, y=4.1, half_width=4.6, z_bot=frustum_z(4.1, 0.42), z_top=frustum_z(4.1, 0.92))


# ---------------------------------------------------------------------------
# 4. MOONLIT INK PAVILION
# ---------------------------------------------------------------------------
def _bm_mountain_ridge(
    bm: bmesh.types.BMesh,
    y: float,
    half_width: float,
    z_bot: float,
    peaks: Sequence[Tuple[float, float, float]],
    thickness: float,
    *,
    mat_idx: int = 0,
) -> None:
    nx = 48
    front_top: List[bmesh.types.BMVert] = []
    front_bot: List[bmesh.types.BMVert] = []
    back_top: List[bmesh.types.BMVert] = []
    back_bot: List[bmesh.types.BMVert] = []
    base_z = frustum_z(y, 0.56)

    for i in range(nx + 1):
        t = (i / float(nx)) * 2.0 - 1.0
        x = t * half_width
        h = 0.08
        for px, ph, pw in peaks:
            d = (x - px) / max(0.15, pw)
            h += ph * math.exp(-(d * d))
        h += 0.045 * math.sin(x * 3.1 + y) + 0.022 * math.cos(x * 7.3)
        zt = base_z + h
        front_top.append(bm.verts.new((x, y, zt)))
        front_bot.append(bm.verts.new((x, y, z_bot)))
        back_top.append(bm.verts.new((x, y + thickness, zt - 0.06)))
        back_bot.append(bm.verts.new((x, y + thickness, z_bot)))

    for i in range(nx):
        f1 = bm.faces.new((front_bot[i], front_bot[i + 1], front_top[i + 1], front_top[i]))
        f2 = bm.faces.new((front_top[i], front_top[i + 1], back_top[i + 1], back_top[i]))
        f1.material_index = mat_idx
        f2.material_index = mat_idx


def _bm_pavilion(
    bm: bmesh.types.BMesh,
    center: Tuple[float, float, float],
    scale: float,
    *,
    tiers: int = 2,
    mi_roof: int = 0,
    mi_pillar: int = 1,
    mi_lattice: int = 2,
    mi_lantern: int = 3,
) -> None:
    cx, cy, cz = center
    sides = 6
    _bm_cyl(bm, (cx, cy, cz - 0.09 * scale), 0.44 * scale, 0.40 * scale, 0.18 * scale, segments=sides, mat_idx=mi_roof)

    z_cur = cz
    for tier in range(tiers):
        s_t = scale * (1.0 - tier * 0.24)
        wall_h = 0.29 * s_t
        _bm_cyl(bm, (cx, cy, z_cur + wall_h * 0.5), 0.25 * s_t, 0.24 * s_t, wall_h * 0.88, segments=sides, mat_idx=mi_lattice)
        # Carved wooden lattice cross-mullion bars wrapping the glowing paper window
        for ring_f in (0.32, 0.64):
            _bm_cyl(bm, (cx, cy, z_cur + wall_h * ring_f), 0.268 * s_t, 0.268 * s_t, 0.016 * s_t, segments=sides, cap_ends=False, mat_idx=mi_pillar)
        for k in range(sides):
            ang = 2.0 * math.pi * k / sides + math.pi / 6.0
            px = cx + math.cos(ang) * 0.30 * s_t
            py = cy + math.sin(ang) * 0.30 * s_t
            _bm_cyl(bm, (px, py, z_cur + wall_h * 0.5), 0.022 * s_t, 0.022 * s_t, wall_h, segments=8, mat_idx=mi_pillar)
            # Mid-face vertical lattice mullion
            ang_m = ang + math.pi / sides
            mx = cx + math.cos(ang_m) * 0.245 * s_t
            my = cy + math.sin(ang_m) * 0.245 * s_t
            _bm_cyl(bm, (mx, my, z_cur + wall_h * 0.5), 0.010 * s_t, 0.010 * s_t, wall_h * 0.88, segments=6, mat_idx=mi_pillar)
            if tier == 0 and math.sin(ang) < 0.4:
                lx = cx + math.cos(ang) * 0.45 * s_t
                ly = cy + math.sin(ang) * 0.45 * s_t
                _bm_sphere(bm, (lx, ly, z_cur + wall_h - 0.05 * s_t), 0.030 * s_t, scale=(0.85, 0.85, 1.3), subdivisions=1, mat_idx=mi_lantern)

        z_eave = z_cur + wall_h
        _bm_cyl(bm, (cx, cy, z_eave + 0.04 * s_t), 0.52 * s_t, 0.34 * s_t, 0.11 * s_t, segments=sides, mat_idx=mi_roof)
        _bm_cyl(bm, (cx, cy, z_eave + 0.14 * s_t), 0.35 * s_t, 0.12 * s_t if tier == tiers - 1 else 0.24 * s_t, 0.14 * s_t, segments=sides, mat_idx=mi_roof)

        for k in range(sides):
            ang = 2.0 * math.pi * k / sides + math.pi / 6.0
            ex = cx + math.cos(ang) * 0.53 * s_t
            ey = cy + math.sin(ang) * 0.53 * s_t
            _bm_box(
                bm,
                (ex, ey, z_eave + 0.035 * s_t),
                (0.14 * s_t, 0.045 * s_t, 0.032 * s_t),
                rot=(0.0, -0.45, ang),
                mat_idx=mi_roof,
            )

        z_cur = z_eave + 0.18 * s_t

    _bm_cyl(bm, (cx, cy, z_cur + 0.11 * scale), 0.024 * scale, 0.005 * scale, 0.22 * scale, segments=8, mat_idx=mi_pillar)


def _build_moonlit_ink_pavilion(col: bpy.types.Collection, style: str) -> None:
    mat_sky = _make_sky_gradient_mat(
        "BD_Ink_Sky",
        [
            (0.00, (0.07, 0.16, 0.19)),
            (0.38, (0.09, 0.22, 0.26)),
            (0.68, (0.04, 0.10, 0.14)),
            (1.00, (0.015, 0.038, 0.062)),
        ],
        strength=1.02,
        stars=True,
        wisps_color=(0.30, 0.52, 0.54),
        wisps_strength=0.18,
    )
    _build_sky_cyclorama(col, "BD_Ink_Cyclorama", mat_sky, y_depth=9.6)

    # Full Moon + Soft Feathered Halo cleanly framed between the two pavilions
    mat_moon = _make_emissive_mat("BD_Ink_Moon", (0.98, 0.92, 0.78), strength=2.9)
    mat_moon_halo = _make_radial_glow_mat("BD_Ink_MoonHalo", (0.58, 0.80, 0.78), (0.14, 0.34, 0.38), strength=1.45, falloff_power=2.6)
    moon_y = 8.4
    moon_pos = (0.38, moon_y, frustum_z(moon_y, 0.85))
    bm_m = bmesh.new()
    _bm_cyl(bm_m, (0.0, 0.0, 0.0), 0.56, 0.56, 0.04, segments=36, rot=(math.pi * 0.5, 0.0, 0.0), mat_idx=0)
    _link_mesh("BD_Ink_FullMoon", bm_m, col, [mat_moon], smooth=True, cast_shadow=False, loc=moon_pos)

    bm_mh = bmesh.new()
    v0 = bm_mh.verts.new((-1.9, 0.0, -1.9))
    v1 = bm_mh.verts.new((1.9, 0.0, -1.9))
    v2 = bm_mh.verts.new((1.9, 0.0, 1.9))
    v3 = bm_mh.verts.new((-1.9, 0.0, 1.9))
    bm_mh.faces.new((v0, v1, v2, v3))
    _link_mesh("BD_Ink_MoonHaloCard", bm_mh, col, [mat_moon_halo], cast_shadow=False, loc=(moon_pos[0], moon_pos[1] + 0.14, moon_pos[2]))

    mat_mtn_1 = _make_surface_mat("BD_Ink_MtnNear", style, (0.035, 0.085, 0.105), accent_color=(0.015, 0.042, 0.06), roughness=0.82)
    mat_mtn_2 = _make_surface_mat("BD_Ink_MtnMid", style, (0.058, 0.135, 0.16), accent_color=(0.03, 0.075, 0.095), roughness=0.80)
    mat_mtn_3 = _make_surface_mat("BD_Ink_MtnFar", style, (0.095, 0.20, 0.23), accent_color=(0.055, 0.125, 0.15), roughness=0.78)
    mat_mtn_4 = _make_surface_mat("BD_Ink_MtnMist", style, (0.14, 0.26, 0.29), accent_color=(0.09, 0.18, 0.21), roughness=0.75)

    bm_mtn = bmesh.new()
    _bm_mountain_ridge(
        bm_mtn, 2.75, frustum_half_x(2.75) * 1.15, frustum_z(2.75, 0.35) - 1.2,
        peaks=[(-1.45, 0.48, 0.72), (-0.42, 0.20, 0.58), (1.62, 0.44, 0.85)],
        thickness=0.35, mat_idx=0,
    )
    _bm_mountain_ridge(
        bm_mtn, 4.35, frustum_half_x(4.35) * 1.18, frustum_z(4.35, 0.35) - 1.4,
        peaks=[(-2.2, 0.88, 1.05), (-0.75, 0.72, 0.82), (1.05, 0.58, 0.95), (2.5, 0.95, 1.1)],
        thickness=0.45, mat_idx=1,
    )
    _bm_mountain_ridge(
        bm_mtn, 6.15, frustum_half_x(6.15) * 1.18, frustum_z(6.15, 0.35) - 1.6,
        peaks=[(-3.2, 1.38, 1.4), (-1.2, 1.24, 1.1), (0.65, 0.92, 1.2), (2.7, 1.18, 1.3)],
        thickness=0.55, mat_idx=2,
    )
    _bm_mountain_ridge(
        bm_mtn, 7.80, frustum_half_x(7.80) * 1.18, frustum_z(7.80, 0.35) - 1.8,
        peaks=[(-4.0, 1.78, 1.7), (-1.9, 1.64, 1.4), (0.8, 1.32, 1.6), (3.5, 1.62, 1.5)],
        thickness=0.60, mat_idx=3,
    )
    _link_mesh("BD_Ink_MountainRanges", bm_mtn, col, [mat_mtn_1, mat_mtn_2, mat_mtn_3, mat_mtn_4], smooth=True)

    mat_roof = _make_surface_mat("BD_Ink_RoofTile", style, (0.04, 0.08, 0.10), accent_color=(0.018, 0.04, 0.055), roughness=0.56)
    mat_pillar = _make_surface_mat("BD_Ink_CrimsonTimber", style, (0.42, 0.09, 0.07), accent_color=(0.20, 0.035, 0.03), roughness=0.50)
    mat_lattice = _make_emissive_mat("BD_Ink_WarmLattice", (1.0, 0.54, 0.14), strength=2.0)
    mat_lantern = _make_emissive_mat("BD_Ink_Lantern", (1.0, 0.42, 0.08), strength=3.4)

    bm_pav = bmesh.new()
    _bm_pavilion(bm_pav, (-1.04, 2.35, frustum_z(2.35, 0.63)), scale=0.80, tiers=2)
    _bm_pavilion(bm_pav, (1.58, 4.10, frustum_z(4.10, 0.68)), scale=0.96, tiers=3)
    _link_mesh("BD_Ink_Pavilions", bm_pav, col, [mat_roof, mat_pillar, mat_lattice, mat_lantern])

    # Translucent procedural ink-wash cloud mist veils (zero hard opaque ribbon edges!)
    mat_mist_1 = _make_mist_veil_mat("BD_Ink_CloudVeilNear", (0.62, 0.80, 0.78), density=0.34, emission_strength=0.62, noise_scale_x=1.2, noise_scale_z=9.0)
    mat_mist_2 = _make_mist_veil_mat("BD_Ink_CloudVeilMid", (0.50, 0.72, 0.72), density=0.30, emission_strength=0.55, noise_scale_x=1.0, noise_scale_z=8.0)
    mat_mist_3 = _make_mist_veil_mat("BD_Ink_CloudVeilFar", (0.42, 0.64, 0.66), density=0.26, emission_strength=0.50, noise_scale_x=0.9, noise_scale_z=7.5)
    _build_mist_plane(col, "BD_Ink_CloudMist1", mat_mist_1, y=2.15, half_width=3.2, z_bot=frustum_z(2.15, 0.55), z_top=frustum_z(2.15, 0.74))
    _build_mist_plane(col, "BD_Ink_CloudMist2", mat_mist_2, y=3.55, half_width=4.6, z_bot=frustum_z(3.55, 0.58), z_top=frustum_z(3.55, 0.80))
    _build_mist_plane(col, "BD_Ink_CloudMist3", mat_mist_3, y=5.35, half_width=5.8, z_bot=frustum_z(5.35, 0.62), z_top=frustum_z(5.35, 0.84))


# ---------------------------------------------------------------------------
# 5. SUNSET LIGHTHOUSE BAY
# ---------------------------------------------------------------------------
def _build_sunset_lighthouse_bay(col: bpy.types.Collection, style: str) -> None:
    rng = random.Random(305)

    # Rich, velvety sunset palette (deep twilight indigo -> plum rose -> burnt tangerine -> amber horizon)
    mat_sky = _make_sky_gradient_mat(
        "BD_Sunset_Sky",
        [
            (0.00, (0.98, 0.46, 0.14)),
            (0.24, (0.92, 0.32, 0.12)),
            (0.45, (0.48, 0.14, 0.28)),
            (0.68, (0.14, 0.08, 0.26)),
            (1.00, (0.045, 0.04, 0.14)),
        ],
        strength=0.96,
        wisps_color=(1.0, 0.56, 0.22),
        wisps_strength=0.28,
    )
    _build_sky_cyclorama(col, "BD_Sunset_Cyclorama", mat_sky, y_depth=9.6)

    # Glowing Golden Sunset Disc + Seamless Radial Atmospheric Halo (ZERO hard circle ring!)
    mat_sun = _make_emissive_mat("BD_Sunset_SunDisc", (1.0, 0.78, 0.34), strength=4.2)
    mat_sun_halo = _make_radial_glow_mat("BD_Sunset_SunHalo", (1.0, 0.60, 0.18), (0.85, 0.24, 0.08), strength=2.6, falloff_power=2.4)
    sun_y = 8.6
    sun_pos = (-0.75, sun_y, frustum_z(sun_y, 0.68))

    bm_sd = bmesh.new()
    _bm_cyl(bm_sd, (0.0, 0.0, 0.0), 0.62, 0.62, 0.04, segments=36, rot=(math.pi * 0.5, 0.0, 0.0), mat_idx=0)
    _link_mesh("BD_Sunset_SunDisc", bm_sd, col, [mat_sun], smooth=True, cast_shadow=False, loc=sun_pos)

    bm_sh = bmesh.new()
    v0 = bm_sh.verts.new((-3.2, 0.0, -3.2))
    v1 = bm_sh.verts.new((3.2, 0.0, -3.2))
    v2 = bm_sh.verts.new((3.2, 0.0, 3.2))
    v3 = bm_sh.verts.new((-3.2, 0.0, 3.2))
    bm_sh.faces.new((v0, v1, v2, v3))
    _link_mesh("BD_Sunset_SunHalo", bm_sh, col, [mat_sun_halo], cast_shadow=False, loc=(sun_pos[0], sun_pos[1] + 0.12, sun_pos[2]))

    # Shimmering Sunset Bay Water
    mat_water = _make_surface_mat(
        "BD_Sunset_BayWater",
        style,
        (0.11, 0.09, 0.20),
        accent_color=(0.42, 0.18, 0.16),
        metallic=0.38,
        roughness=0.14,
        bump_scale=28.0,
        bump_strength=0.10,
    )
    bm_sea = bmesh.new()
    y_sea_near, y_sea_far = 1.45, 8.8
    z_sea_near = frustum_z(y_sea_near, 0.54)
    z_sea_far = frustum_z(y_sea_far, 0.66)
    v0 = bm_sea.verts.new((-6.5, y_sea_near, z_sea_near))
    v1 = bm_sea.verts.new((6.5, y_sea_near, z_sea_near))
    v2 = bm_sea.verts.new((6.5, y_sea_far, z_sea_far))
    v3 = bm_sea.verts.new((-6.5, y_sea_far, z_sea_far))
    bm_sea.faces.new((v0, v1, v2, v3))
    _link_mesh("BD_Sunset_BayWaterPlane", bm_sea, col, [mat_water], smooth=True, cast_shadow=False)

    mat_shimmer = _make_emissive_mat("BD_Sunset_WaterShimmer", (1.0, 0.56, 0.16), strength=2.6, alpha=0.52, additive=True)
    bm_shim = bmesh.new()
    for k in range(13):
        t = k / 12.0
        sy = 2.0 + t * 5.8
        sz = z_sea_near + (sy - y_sea_near) / (y_sea_far - y_sea_near) * (z_sea_far - z_sea_near) + 0.02
        sx = -0.30 - t * 0.42 + rng.uniform(-0.12, 0.12)
        sw = 0.22 + t * 0.68
        _bm_box(bm_shim, (sx, sy, sz), (sw, 0.065, 0.012), mat_idx=0)
    _link_mesh("BD_Sunset_WaterReflections", bm_shim, col, [mat_shimmer], cast_shadow=False)

    # Coastal Basalt Cliff Headlands
    mat_cliff = _make_surface_mat(
        "BD_Sunset_CliffRock",
        style,
        (0.11, 0.085, 0.14),
        accent_color=(0.05, 0.04, 0.08),
        roughness=0.84,
        bump_scale=10.0,
    )
    bm_cliff = bmesh.new()
    lh_y = 3.35
    lh_x = 1.24
    # Lowered slightly so ENTIRE lighthouse + crimson finial sits cleanly inside the upper-right frame!
    lh_top_z = frustum_z(lh_y, 0.62)
    _bm_cyl(bm_cliff, (lh_x + 0.42, lh_y + 0.15, lh_top_z - 0.55), 1.42, 0.86, 1.12, segments=9, mat_idx=0)
    _bm_cyl(bm_cliff, (lh_x - 0.18, lh_y - 0.08, lh_top_z - 0.62), 0.72, 0.42, 1.10, segments=8, mat_idx=0)
    _bm_cyl(bm_cliff, (lh_x + 1.18, lh_y + 0.35, lh_top_z - 0.44), 1.28, 0.94, 1.30, segments=8, mat_idx=0)
    _bm_cyl(bm_cliff, (-2.38, 5.15, frustum_z(5.15, 0.65) - 0.65), 1.65, 1.05, 1.35, segments=9, mat_idx=0)
    _bm_cyl(bm_cliff, (-1.45, 4.80, frustum_z(4.80, 0.62) - 0.45), 0.45, 0.20, 0.92, segments=7, mat_idx=0)
    _link_mesh("BD_Sunset_CoastalCliffs", bm_cliff, col, [mat_cliff])

    # Hero Coastal Striped Lighthouse + Keeper's Cottage + Feathered Beam originating from Lantern
    mat_lh_cream = _make_surface_mat("BD_Sunset_LHCream", style, (0.88, 0.80, 0.68), accent_color=(0.56, 0.46, 0.38), roughness=0.58)
    mat_lh_red = _make_surface_mat("BD_Sunset_LHCrimson", style, (0.62, 0.13, 0.12), accent_color=(0.30, 0.06, 0.06), roughness=0.56)
    mat_lh_dark = _make_surface_mat("BD_Sunset_LHMetal", style, (0.08, 0.08, 0.11), metallic=0.65, roughness=0.38)
    mat_lh_lamp = _make_emissive_mat("BD_Sunset_LHLamp", (1.0, 0.88, 0.56), strength=6.5)
    mat_lh_beam = _make_soft_beam_mat(
        "BD_Sunset_LHBeam",
        (1.0, 0.80, 0.40),
        strength=1.55,
        edge_power=2.6,
        length_fade_axis="Z",
        fade_invert=True,
    )

    bm_lh = bmesh.new()
    band_h = 0.125
    for b in range(5):
        r_bot = 0.138 - b * 0.010
        r_top = 0.138 - (b + 1) * 0.010
        mi = 0 if b % 2 == 0 else 1
        _bm_cyl(bm_lh, (lh_x, lh_y, lh_top_z + (b + 0.5) * band_h), r_bot, r_top, band_h * 1.01, segments=16, mat_idx=mi)
    z_gal = lh_top_z + 5 * band_h
    _bm_cyl(bm_lh, (lh_x, lh_y, z_gal + 0.02), 0.128, 0.138, 0.036, segments=16, mat_idx=2)
    z_lamp = z_gal + 0.095
    _bm_cyl(bm_lh, (lh_x, lh_y, z_lamp), 0.076, 0.076, 0.12, segments=14, mat_idx=3)
    _bm_cyl(bm_lh, (lh_x, lh_y, z_gal + 0.20), 0.098, 0.010, 0.105, segments=14, mat_idx=1)
    _bm_cyl(bm_lh, (lh_x, lh_y, z_gal + 0.275), 0.009, 0.003, 0.075, segments=8, mat_idx=2)
    # Keeper's cottage
    _bm_box(bm_lh, (lh_x + 0.24, lh_y + 0.04, lh_top_z + 0.085), (0.24, 0.16, 0.15), mat_idx=0)
    _bm_box(bm_lh, (lh_x + 0.24, lh_y + 0.04, lh_top_z + 0.18), (0.27, 0.19, 0.05), mat_idx=1)
    _bm_box(bm_lh, (lh_x + 0.23, lh_y - 0.045, lh_top_z + 0.09), (0.052, 0.015, 0.052), mat_idx=3)
    _link_mesh("BD_Sunset_Lighthouse", bm_lh, col, [mat_lh_cream, mat_lh_red, mat_lh_dark, mat_lh_lamp])

    # Seamless Feathered Searchlight Beam anchored strictly at the lantern cupola (ZERO floating cut edge!)
    beam_len = 2.9
    dir_v = Vector((-0.96, -0.10, 0.12)).normalized()
    beam_center = Vector((lh_x, lh_y, z_lamp)) + dir_v * (beam_len * 0.5)
    beam_rot = dir_v.to_track_quat("-Z", "Y").to_euler()  # local +Z points back to lantern apex (r2=0.05), -Z flares out (r1=0.46)
    bm_beam = bmesh.new()
    _bm_cyl(bm_beam, (0.0, 0.0, 0.0), 0.46, 0.05, beam_len, segments=24, cap_ends=False, mat_idx=0)
    _link_mesh(
        "BD_Sunset_LighthouseBeam",
        bm_beam,
        col,
        [mat_lh_beam],
        smooth=True,
        cast_shadow=False,
        loc=(beam_center.x, beam_center.y, beam_center.z),
        rot=(beam_rot.x, beam_rot.y, beam_rot.z),
    )

    # Warm Candle-Lit Cream & Coral Paper Balloons (3D shaded + subtle internal glow!)
    mat_bal_cream = _make_surface_mat("BD_Sunset_BalloonCream", style, (0.96, 0.84, 0.64), accent_color=(0.76, 0.56, 0.36), roughness=0.68)
    mat_bal_peach = _make_surface_mat("BD_Sunset_BalloonPeach", style, (0.94, 0.54, 0.38), accent_color=(0.64, 0.26, 0.22), roughness=0.68)
    for m_b, em_col in ((mat_bal_cream, (1.0, 0.72, 0.34)), (mat_bal_peach, (1.0, 0.48, 0.20))):
        bsdf = next((n for n in m_b.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is not None:
            bsdf.inputs["Emission Color"].default_value = _rgba(em_col)
            bsdf.inputs["Emission Strength"].default_value = 0.55
    mat_bal_basket = _make_surface_mat("BD_Sunset_BalloonBasket", style, (0.20, 0.13, 0.09), roughness=0.78)
    mat_bal_flame = _make_emissive_mat("BD_Sunset_BalloonFlame", (1.0, 0.70, 0.20), strength=4.0)

    bm_bal = bmesh.new()
    balloon_coords = [
        (-1.28, 2.65, 0.84, 0.115),
        (-0.58, 3.30, 0.89, 0.105),
        (0.18, 2.85, 0.85, 0.092),
        (-1.82, 4.15, 0.81, 0.145),
        (-0.22, 4.50, 0.82, 0.125),
        (0.62, 4.95, 0.87, 0.135),
        (-1.05, 5.45, 0.87, 0.155),
        (2.05, 4.65, 0.85, 0.125),
        (-0.42, 6.20, 0.79, 0.135),
        (1.42, 6.00, 0.91, 0.145),
        (-2.35, 5.80, 0.89, 0.155),
    ]
    for idx, (bx, by, fy, br) in enumerate(balloon_coords):
        bz = frustum_z(by, fy)
        mi = 0 if idx % 2 == 0 else 1
        _bm_sphere(bm_bal, (bx, by, bz), br, scale=(0.88, 0.88, 1.12), subdivisions=2, mat_idx=mi)
        _bm_cyl(bm_bal, (bx, by, bz - br * 0.94), br * 0.34, br * 0.62, br * 0.54, segments=10, mat_idx=mi)
        _bm_sphere(bm_bal, (bx, by, bz - br * 1.18), br * 0.16, subdivisions=1, mat_idx=3)
        _bm_box(bm_bal, (bx, by, bz - br * 1.48), (br * 0.34, br * 0.34, br * 0.28), mat_idx=2)
    _link_mesh("BD_Sunset_PaperBalloons", bm_bal, col, [mat_bal_cream, mat_bal_peach, mat_bal_basket, mat_bal_flame], smooth=True, cast_shadow=False)


# ---------------------------------------------------------------------------
# 6. LANTERN CLOUD SEA
# ---------------------------------------------------------------------------
def _build_lantern_cloud_sea(col: bpy.types.Collection, style: str) -> None:
    rng = random.Random(306)

    mat_sky = _make_sky_gradient_mat(
        "BD_Lantern_Sky",
        [
            (0.00, (0.22, 0.14, 0.28)),
            (0.30, (0.10, 0.11, 0.28)),
            (0.58, (0.035, 0.055, 0.18)),
            (1.00, (0.012, 0.018, 0.075)),
        ],
        strength=0.98,
        stars=True,
        wisps_color=(0.28, 0.24, 0.52),
        wisps_strength=0.16,
    )
    _build_sky_cyclorama(col, "BD_Lantern_Cyclorama", mat_sky, y_depth=9.6)

    # Velvety Soft Twilight Cumulus Cloud Sea (smooth indigo-violet crests + warm amber lantern bounce)
    mat_cloud_near = _make_cloud_velvet_mat("BD_Lantern_CloudNear", (0.12, 0.14, 0.30), (0.34, 0.19, 0.14))
    mat_cloud_mid = _make_cloud_velvet_mat("BD_Lantern_CloudMid", (0.17, 0.18, 0.38), (0.42, 0.24, 0.18))
    mat_cloud_far = _make_cloud_velvet_mat("BD_Lantern_CloudFar", (0.24, 0.22, 0.44), (0.48, 0.30, 0.24))

    bm_clouds = bmesh.new()
    cloud_rows = [
        (2.15, 12, 0.58, 0.42, 0),
        (3.85, 16, 0.63, 0.68, 1),
        (6.05, 18, 0.68, 1.05, 2),
    ]
    for cy, count, base_fy, rad_base, mi in cloud_rows:
        hx = frustum_half_x(cy) * 1.18
        for i in range(count):
            t = (i + 0.5) / float(count) * 2.0 - 1.0
            cx = t * hx + rng.uniform(-0.22, 0.22)
            cz = frustum_z(cy, base_fy + rng.uniform(-0.035, 0.045)) - rad_base * 0.44
            r = rad_base * rng.uniform(0.75, 1.32)
            _bm_sphere(bm_clouds, (cx, cy, cz), r, scale=(1.45, 0.85, 0.62), subdivisions=2, mat_idx=mi)
            _bm_sphere(bm_clouds, (cx + r * 0.55, cy + 0.12, cz + r * 0.14), r * 0.72, scale=(1.25, 0.8, 0.58), subdivisions=2, mat_idx=mi)
            _bm_sphere(bm_clouds, (cx - r * 0.52, cy - 0.08, cz - r * 0.06), r * 0.66, scale=(1.3, 0.8, 0.55), subdivisions=2, mat_idx=mi)
    _link_mesh("BD_Lantern_CloudSea", bm_clouds, col, [mat_cloud_near, mat_cloud_mid, mat_cloud_far], smooth=True)

    # AgX-Rich Golden Saffron & Honey-Amber Rising Kongming Sky-Lantern Constellation
    mat_lan_gold = _make_lantern_glow_mat("BD_Lantern_PaperGold", warm_shift=0.0)
    mat_lan_amber = _make_lantern_glow_mat("BD_Lantern_PaperAmber", warm_shift=0.9)
    mat_lan_core = _make_emissive_mat("BD_Lantern_FlameCore", (1.0, 0.82, 0.34), strength=5.5)
    mat_lan_rim = _make_surface_mat("BD_Lantern_BambooRim", style, (0.14, 0.07, 0.03), roughness=0.75)

    bm_lan = bmesh.new()
    for i in range(44):
        frac = i / 43.0
        ly = 1.65 + (frac ** 1.15) * 5.75 + rng.uniform(-0.22, 0.22)
        ly = max(1.45, ly)
        hx = frustum_half_x(ly) * 0.88
        curve_x = math.sin((frac - 0.15) * 4.2) * hx * 0.58
        lx = curve_x + rng.uniform(-hx * 0.42, hx * 0.42)
        fy = 0.60 + 0.34 * ((frac * 0.72 + rng.uniform(0.0, 0.38)) % 1.0)
        lz = frustum_z(ly, min(0.95, fy))

        lr = (0.040 + 0.028 * (ly / 4.0)) * rng.uniform(0.74, 1.22)
        lh = lr * 1.55
        tilt = (rng.uniform(-0.14, 0.14), rng.uniform(-0.14, 0.14), rng.uniform(0.0, math.pi))
        shell_mi = 0 if i % 3 != 0 else 1

        _bm_cyl(bm_lan, (lx, ly, lz), lr * 0.66, lr * 1.02, lh * 0.74, segments=8, rot=tilt, mat_idx=shell_mi)
        _bm_cyl(bm_lan, (lx, ly, lz + lh * 0.46), lr * 1.02, lr * 0.52, lh * 0.22, segments=8, rot=tilt, mat_idx=shell_mi)
        _bm_cyl(bm_lan, (lx, ly, lz - lh * 0.38), lr * 0.64, lr * 0.64, lh * 0.05, segments=8, rot=tilt, cap_ends=False, mat_idx=3)
        _bm_sphere(bm_lan, (lx, ly, lz - lh * 0.24), lr * 0.32, subdivisions=1, mat_idx=2)

    _link_mesh(
        "BD_Lantern_Constellation",
        bm_lan,
        col,
        [mat_lan_gold, mat_lan_amber, mat_lan_core, mat_lan_rim],
        smooth=False,
        cast_shadow=False,
    )

    mat_mist = _make_mist_veil_mat("BD_Lantern_WarmGlowMist", (0.76, 0.42, 0.16), density=0.16, emission_strength=0.58)
    _build_mist_plane(col, "BD_Lantern_MistGlow", mat_mist, y=4.6, half_width=5.4, z_bot=frustum_z(4.6, 0.48), z_top=frustum_z(4.6, 0.80))


# ---------------------------------------------------------------------------
# Public Builder API
# ---------------------------------------------------------------------------
_BUILDERS = {
    "frozen_megacity": _build_frozen_megacity,
    "neon_rain_canyon": _build_neon_rain_canyon,
    "gothic_rose_cathedral": _build_gothic_rose_cathedral,
    "moonlit_ink_pavilion": _build_moonlit_ink_pavilion,
    "sunset_lighthouse_bay": _build_sunset_lighthouse_bay,
    "lantern_cloud_sea": _build_lantern_cloud_sea,
}


def build_backdrop(
    theme: str,
    style: str = "arcane",
    collection: Optional[bpy.types.Collection] = None,
) -> bpy.types.Collection:
    """Build one of the 6 procedural backdrop worlds strictly at ``Y >= +0.58 m``."""
    if theme not in _BUILDERS:
        raise ValueError(f"Unknown backdrop theme {theme!r}. Available: {sorted(_BUILDERS)}")
    if style not in ("pbr", "arcane", "cel"):
        raise ValueError(f"Unknown style {style!r}. Choose from ('pbr', 'arcane', 'cel').")

    col_name = f"Layer03_Backdrop_{theme}"
    if collection is not None:
        col = collection
    else:
        col = _ensure_collection(col_name)

    _BUILDERS[theme](col, style)
    bpy.context.view_layer.update()
    return col


# ---------------------------------------------------------------------------
# Standalone CLI
# ---------------------------------------------------------------------------
def _parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    if argv is None:
        argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser(description="Build any of 6 procedural 3-layer backdrop worlds in Blender.")
    ap.add_argument("--theme", choices=tuple(BACKDROP_CATALOG.keys()), default="sunset_lighthouse_bay")
    ap.add_argument("--style", choices=("pbr", "arcane", "cel"), default="arcane")
    ap.add_argument("--mood", choices=("warm_gold", "cyber_cold", "crimson_noir", "jade_dawn"), default=None)
    ap.add_argument("--width", type=int, default=1280)
    ap.add_argument("--height", type=int, default=720)
    ap.add_argument("--samples", type=int, default=48)
    ap.add_argument("--device", type=str, default="AUTO")
    ap.add_argument("--out", type=Path, default=None, help="Optional output .blend path")
    ap.add_argument("--render", type=Path, default=None, help="Optional output PNG render path")
    ap.add_argument("--list", action="store_true", help="Print all 6 backdrop themes and exit")
    return ap.parse_args(argv)


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = _parse_args(argv)
    if args.list:
        print(f"Modular Backdrop Catalog ({len(BACKDROP_CATALOG)} themes, strict Y >= +{BACKDROP_MIN_Y:.2f} m):")
        for k, meta in BACKDROP_CATALOG.items():
            print(f"  - {k:24s} [{meta['default_mood']:12s}] {meta['summary']}")
        return 0

    kit = _import_stylized_kit()
    if kit is not None and hasattr(kit, "clear_scene"):
        kit.clear_scene()
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)

    scene = bpy.context.scene
    mood = args.mood or BACKDROP_CATALOG[args.theme]["default_mood"]
    bd_col = build_backdrop(args.theme, style=args.style)

    if kit is not None:
        kit.setup_locked_camera(scene, mode="hero")
        kit.setup_render(scene, style=args.style, width=args.width, height=args.height, samples=args.samples, device=args.device)
        kit.setup_3layer_lighting(scene, mood=mood, style=args.style, backdrop_col=bd_col)

    if args.out is not None:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(args.out.resolve()))
        print(f"[backdrop_pack] Saved {args.out}")

    if args.render is not None:
        args.render.parent.mkdir(parents=True, exist_ok=True)
        scene.render.filepath = str(args.render.resolve())
        bpy.ops.render.render(write_still=True)
        print(f"[backdrop_pack] Rendered {args.render}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
