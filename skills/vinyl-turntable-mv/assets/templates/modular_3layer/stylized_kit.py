#!/usr/bin/env python3
"""Shared procedural geometry, stylized shaders, camera, lighting & render kit
for the v3.0 Modular 3-Layer Vinyl Asset Library (Blender 5.3+ Cycles).

Zero external textures, fonts, or linked libraries required.
Spatial contract (`1 BU = 1.0 m`, Z-up):
  - Turntable footprint: |X| <= 0.26 m, |Y| <= 0.22 m, chassis Z in [0.0, 0.10 m]
  - Vinyl platter top:   Z = +0.098 m, radius R = 0.150 m
  - Stage socket:        flat pad at Z <= 0.0, clearance |X| <= 0.275, |Y| <= 0.235
  - Stage cliff rear:    Y <= +0.42 m (never protrude past Y = +0.44 m)
  - Backdrop start:      Y >= +0.58 m
"""

from __future__ import annotations

import math
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

# Locked spatial constants exported for all 3 packs & composer CLI
VINYL_TOP_Z = 0.098
VINYL_RADIUS = 0.150
STAGE_CLIFF_MAX_Y = 0.420
BACKDROP_MIN_Y = 0.580

HERO_CAM_LOC = (-0.025, -0.820, 0.580)
HERO_CAM_ROT_DEG = (63.0, 0.0, -0.5)
HERO_CAM_LENS_MM = 35.0
HERO_CAM_SENSOR_MM = 36.0
HERO_CAM_FSTOP = 3.6


# ---------------------------------------------------------------------------
# 1. Scene & Collection Management
# ---------------------------------------------------------------------------

def ensure_collection(
    name: str,
    parent: Optional[bpy.types.Collection] = None,
) -> bpy.types.Collection:
    """Return existing collection `name` or create and link it under `parent`."""
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
    target = parent if parent is not None else bpy.context.scene.collection
    if col.name not in target.children:
        target.children.link(col)
    return col


def clear_scene() -> None:
    """Reset the active scene cleanly, removing objects and orphan datablocks."""
    scene = bpy.context.scene
    if hasattr(scene, "compositing_node_group"):
        scene.compositing_node_group = None

    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)

    for col in list(bpy.data.collections):
        bpy.data.collections.remove(col, do_unlink=True)

    for block_pool in (
        bpy.data.meshes,
        bpy.data.curves,
        bpy.data.materials,
        bpy.data.lights,
        bpy.data.cameras,
        bpy.data.worlds,
        bpy.data.node_groups,
        bpy.data.images,
    ):
        for datablock in list(block_pool):
            if datablock.users == 0:
                block_pool.remove(datablock)


def _link_object(obj: bpy.types.Object, col: Optional[bpy.types.Collection]) -> bpy.types.Object:
    target = col if col is not None else bpy.context.scene.collection
    if obj.name not in target.objects:
        target.objects.link(obj)
    return obj


def _set_smooth_or_flat(mesh: bpy.types.Mesh, smooth: bool) -> None:
    if len(mesh.polygons) > 0:
        mesh.polygons.foreach_set("use_smooth", [smooth] * len(mesh.polygons))


def _assign_mat(obj: bpy.types.Object, mat: Optional[bpy.types.Material]) -> None:
    if mat is None or not hasattr(obj.data, "materials"):
        return
    if len(obj.data.materials) == 0:
        obj.data.materials.append(mat)
    else:
        obj.data.materials[0] = mat


def _apply_weighted_normal(obj: bpy.types.Object) -> None:
    if obj.type != "MESH":
        return
    try:
        mod = obj.modifiers.new(name="WeightedNormal", type="WEIGHTED_NORMAL")
        mod.keep_sharp = True
    except Exception:
        pass


# ---------------------------------------------------------------------------
# 2. Procedural Hard-Surface Primitives (Real Bevels, Zero Soft White-Box)
# ---------------------------------------------------------------------------

def add_beveled_box(
    name: str,
    loc: Sequence[float] = (0.0, 0.0, 0.0),
    size: Sequence[float] = (0.1, 0.1, 0.1),
    rot_euler: Sequence[float] = (0.0, 0.0, 0.0),
    bevel_width: float = 0.004,
    bevel_segments: int = 2,
    mat: Optional[bpy.types.Material] = None,
    col: Optional[bpy.types.Collection] = None,
    shade_smooth: bool = False,
) -> bpy.types.Object:
    """Create a beveled hard-surface box centered at `loc` with full dimensions `size`."""
    sx, sy, sz = (max(1e-4, float(v)) for v in size)
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)

    bw = min(float(bevel_width), 0.38 * min(sx, sy, sz))
    if bw > 1e-5 and bevel_segments > 0:
        bmesh.ops.bevel(
            bm,
            geom=list(bm.edges),
            offset=bw,
            segments=max(1, int(bevel_segments)),
            profile=0.5,
            affect="EDGES",
            clamp_overlap=True,
        )

    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()

    _set_smooth_or_flat(mesh, shade_smooth)
    obj = bpy.data.objects.new(name, mesh)
    obj.location = tuple(float(v) for v in loc)
    obj.rotation_euler = tuple(float(v) for v in rot_euler)
    _assign_mat(obj, mat)
    _link_object(obj, col)
    if shade_smooth:
        _apply_weighted_normal(obj)
    return obj


def add_beveled_cyl(
    name: str,
    loc: Sequence[float] = (0.0, 0.0, 0.0),
    radius: float = 0.05,
    depth: float = 0.05,
    rot_euler: Sequence[float] = (0.0, 0.0, 0.0),
    vertices: int = 32,
    bevel_width: float = 0.003,
    bevel_segments: int = 2,
    mat: Optional[bpy.types.Material] = None,
    col: Optional[bpy.types.Collection] = None,
    radius2: Optional[float] = None,
    shade_smooth: bool = True,
) -> bpy.types.Object:
    """Create a beveled cylinder or tapered frustum centered at `loc`."""
    r1 = max(1e-4, float(radius))
    r2 = r1 if radius2 is None else max(0.0, float(radius2))
    dep = max(1e-4, float(depth))

    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=max(6, int(vertices)),
        radius1=r1,
        radius2=r2,
        depth=dep,
    )

    cap_edges = [
        e for e in bm.edges
        if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-4
        and abs(abs(e.verts[0].co.z) - dep * 0.5) < 1e-3
    ]
    min_r = min(r1, r2) if r2 > 1e-4 else r1
    bw = min(float(bevel_width), 0.35 * min(min_r, dep))
    if bw > 1e-5 and bevel_segments > 0 and cap_edges:
        bmesh.ops.bevel(
            bm,
            geom=cap_edges,
            offset=bw,
            segments=max(1, int(bevel_segments)),
            profile=0.5,
            affect="EDGES",
            clamp_overlap=True,
        )

    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()

    _set_smooth_or_flat(mesh, shade_smooth)
    obj = bpy.data.objects.new(name, mesh)
    obj.location = tuple(float(v) for v in loc)
    obj.rotation_euler = tuple(float(v) for v in rot_euler)
    _assign_mat(obj, mat)
    _link_object(obj, col)
    if shade_smooth:
        _apply_weighted_normal(obj)
    return obj


def add_torus_ring(
    name: str,
    loc: Sequence[float] = (0.0, 0.0, 0.0),
    major_radius: float = 0.12,
    minor_radius: float = 0.008,
    rot_euler: Sequence[float] = (0.0, 0.0, 0.0),
    major_seg: int = 48,
    minor_seg: int = 16,
    mat: Optional[bpy.types.Material] = None,
    col: Optional[bpy.types.Collection] = None,
) -> bpy.types.Object:
    """Create a smooth torus ring centered at `loc` (ideal for orrery rings, trims, halos)."""
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    rings: List[List[bmesh.types.BMVert]] = []
    for i in range(major_seg):
        theta = 2.0 * math.pi * i / float(major_seg)
        ct, st = math.cos(theta), math.sin(theta)
        ring_v: List[bmesh.types.BMVert] = []
        for j in range(minor_seg):
            phi = 2.0 * math.pi * j / float(minor_seg)
            cp, sp = math.cos(phi), math.sin(phi)
            rr = major_radius + minor_radius * cp
            ring_v.append(bm.verts.new((rr * ct, rr * st, minor_radius * sp)))
        rings.append(ring_v)

    for i in range(major_seg):
        r_a = rings[i]
        r_b = rings[(i + 1) % major_seg]
        for j in range(minor_seg):
            jn = (j + 1) % minor_seg
            bm.faces.new((r_a[j], r_b[j], r_b[jn], r_a[jn]))

    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()

    _set_smooth_or_flat(mesh, True)
    obj = bpy.data.objects.new(name, mesh)
    obj.location = tuple(float(v) for v in loc)
    obj.rotation_euler = tuple(float(v) for v in rot_euler)
    _assign_mat(obj, mat)
    _link_object(obj, col)
    return obj


def add_uv_sphere(
    name: str,
    loc: Sequence[float] = (0.0, 0.0, 0.0),
    radius: float = 0.015,
    scale: Sequence[float] = (1.0, 1.0, 1.0),
    segments: int = 24,
    rings: int = 14,
    mat: Optional[bpy.types.Material] = None,
    col: Optional[bpy.types.Collection] = None,
) -> bpy.types.Object:
    """Create a smooth UV sphere (globes, bulbs, finials, droplets)."""
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segments, v_segments=rings, radius=float(radius))
    if tuple(scale) != (1.0, 1.0, 1.0):
        bmesh.ops.scale(bm, vec=tuple(float(s) for s in scale), verts=bm.verts)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()

    _set_smooth_or_flat(mesh, True)
    obj = bpy.data.objects.new(name, mesh)
    obj.location = tuple(float(v) for v in loc)
    _assign_mat(obj, mat)
    _link_object(obj, col)
    return obj


def add_tube_path(
    name: str,
    points: Sequence[Sequence[float]],
    radius: float = 0.004,
    bevel_resolution: int = 6,
    mat: Optional[bpy.types.Material] = None,
    col: Optional[bpy.types.Collection] = None,
) -> bpy.types.Object:
    """Create a smooth tubular curve through 3D points (tonearms, coolant pipes, arches)."""
    curve = bpy.data.curves.new(name, type="CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = float(radius)
    curve.bevel_resolution = int(bevel_resolution)
    curve.use_fill_caps = True

    spline = curve.splines.new("POLY")
    spline.points.add(len(points) - 1)
    for idx, pt in enumerate(points):
        spline.points[idx].co = (float(pt[0]), float(pt[1]), float(pt[2]), 1.0)

    obj = bpy.data.objects.new(name, curve)
    _assign_mat(obj, mat)
    _link_object(obj, col)
    return obj


# ---------------------------------------------------------------------------
# 3. Procedural Material Library (PBR / Impasto 2D-in-3D / Cycles-Native Cel)
# ---------------------------------------------------------------------------

def _rgba(col: Sequence[float], alpha: float = 1.0) -> Tuple[float, float, float, float]:
    if len(col) >= 4:
        return (float(col[0]), float(col[1]), float(col[2]), float(col[3]))
    return (float(col[0]), float(col[1]), float(col[2]), float(alpha))


def _clamp_rgb(rgb: Sequence[float]) -> Tuple[float, float, float]:
    return (
        max(0.0, min(1.0, float(rgb[0]))),
        max(0.0, min(1.0, float(rgb[1]))),
        max(0.0, min(1.0, float(rgb[2]))),
    )


def make_pbr_mat(
    name: str,
    base_color: Sequence[float],
    metallic: float = 0.0,
    roughness: float = 0.4,
    emission: Optional[Sequence[float]] = None,
    emission_strength: float = 0.0,
    coat: float = 0.0,
    bump_scale: float = 25.0,
    bump_strength: float = 0.08,
    ao_darken: float = 0.22,
) -> bpy.types.Material:
    """Procedural hard-surface Cycles PBR material with AO crevice grime & micro-bump."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (620, 0)

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (300, 0)
    bsdf.inputs["Metallic"].default_value = float(metallic)
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = float(coat)
        bsdf.inputs["Coat Roughness"].default_value = 0.14

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-680, -120)

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-440, -180)
    noise.inputs["Scale"].default_value = float(bump_scale)
    noise.inputs["Detail"].default_value = 6.0
    noise.inputs["Roughness"].default_value = 0.62
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    # Subtle AO crevice darkening for crisp mechanical relief
    base_col = _rgba(base_color)
    crevice_col = (
        base_col[0] * (1.0 - 0.65 * ao_darken),
        base_col[1] * (1.0 - 0.62 * ao_darken),
        min(1.0, base_col[2] * (1.0 - 0.52 * ao_darken) + 0.008 * ao_darken),
        1.0,
    )
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (-240, 260)
    ao.samples = 8
    ao.inputs["Distance"].default_value = 0.055

    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.location = (40, 200)
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MIX"
    mix_ao.inputs[6].default_value = crevice_col
    mix_ao.inputs[7].default_value = base_col
    nt.links.new(ao.outputs["AO"], mix_ao.inputs["Factor"])
    nt.links.new(mix_ao.outputs[2], bsdf.inputs["Base Color"])

    # Micro-roughness variation around target roughness
    r_map = nt.nodes.new("ShaderNodeMapRange")
    r_map.location = (-160, -60)
    r_map.inputs["From Min"].default_value = 0.25
    r_map.inputs["From Max"].default_value = 0.78
    r_map.inputs["To Min"].default_value = max(0.03, float(roughness) - 0.09)
    r_map.inputs["To Max"].default_value = min(0.96, float(roughness) + 0.11)
    nt.links.new(noise.outputs["Fac"], r_map.inputs["Value"])
    nt.links.new(r_map.outputs["Result"], bsdf.inputs["Roughness"])

    if bump_strength > 1e-4:
        bmp = nt.nodes.new("ShaderNodeBump")
        bmp.location = (40, -240)
        bmp.inputs["Strength"].default_value = float(bump_strength)
        bmp.inputs["Distance"].default_value = 0.0018
        nt.links.new(noise.outputs["Fac"], bmp.inputs["Height"])
        nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])

    if emission is not None and emission_strength > 0.0:
        bsdf.inputs["Emission Color"].default_value = _rgba(emission)
        bsdf.inputs["Emission Strength"].default_value = float(emission_strength)

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_impasto_mat(
    name: str,
    base_color: Sequence[float],
    accent_color: Optional[Sequence[float]] = None,
    metallic: float = 0.0,
    roughness: float = 0.55,
    brush_scale: float = 18.0,
    emission: Optional[Sequence[float]] = None,
    emission_strength: float = 0.0,
) -> bpy.types.Material:
    """Procedural 3-pass painterly palette-knife brushstroke PBR shader (zero external textures)."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    b_rgb = _clamp_rgb(base_color)
    # Cool Prussian shadow wash & warm lifted accent strokes
    shad_rgb = (
        max(0.004, b_rgb[0] * 0.42),
        max(0.006, b_rgb[1] * 0.48),
        min(1.0, max(0.015, b_rgb[2] * 0.62 + 0.018)),
    )
    if accent_color is None:
        acc_rgb = (
            min(1.0, b_rgb[0] * 1.28 + 0.045),
            min(1.0, b_rgb[1] * 1.20 + 0.030),
            min(1.0, b_rgb[2] * 1.08 + 0.015),
        )
    else:
        acc_rgb = _clamp_rgb(accent_color)

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (820, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (520, 0)
    bsdf.inputs["Metallic"].default_value = float(metallic)
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.45 if metallic > 0.2 else 0.34

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-980, 0)

    # Anisotropic diagonal stroke mapping
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.location = (-780, 0)
    mp.inputs["Rotation"].default_value = (0.28, -0.18, 0.42)
    mp.inputs["Scale"].default_value = (float(brush_scale), float(brush_scale) * 0.26, float(brush_scale) * 0.65)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    # Pass 1: Broad directional underpainting wash
    n_broad = nt.nodes.new("ShaderNodeTexNoise")
    n_broad.location = (-520, 260)
    n_broad.inputs["Scale"].default_value = 0.65
    n_broad.inputs["Detail"].default_value = 3.0
    n_broad.inputs["Distortion"].default_value = 0.45
    nt.links.new(mp.outputs["Vector"], n_broad.inputs["Vector"])

    # Pass 2: Planar palette-knife chisel facets (Voronoi F1)
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.location = (-520, 0)
    vor.feature = "F1"
    vor.inputs["Scale"].default_value = 1.85
    vor.inputs["Randomness"].default_value = 0.78
    nt.links.new(mp.outputs["Vector"], vor.inputs["Vector"])

    # Pass 3: Fine dry-brush bristle striations
    n_bristle = nt.nodes.new("ShaderNodeTexNoise")
    n_bristle.location = (-520, -260)
    n_bristle.inputs["Scale"].default_value = 4.2
    n_bristle.inputs["Detail"].default_value = 8.0
    n_bristle.inputs["Roughness"].default_value = 0.58
    nt.links.new(mp.outputs["Vector"], n_bristle.inputs["Vector"])

    # Blend Pass 1 + Pass 2 into painterly 3-tone color ramp
    mix_p1 = nt.nodes.new("ShaderNodeMix")
    mix_p1.location = (-220, 220)
    mix_p1.data_type = "RGBA"
    mix_p1.inputs[6].default_value = _rgba(shad_rgb)
    mix_p1.inputs[7].default_value = _rgba(b_rgb)
    nt.links.new(n_broad.outputs["Fac"], mix_p1.inputs["Factor"])

    ramp_acc = nt.nodes.new("ShaderNodeValToRGB")
    ramp_acc.location = (-260, 0)
    ramp_acc.color_ramp.elements[0].position = 0.48
    ramp_acc.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ramp_acc.color_ramp.elements[1].position = 0.76
    ramp_acc.color_ramp.elements[1].color = (0.72, 0.72, 0.72, 1.0)
    nt.links.new(vor.outputs["Distance"], ramp_acc.inputs["Fac"])

    mix_p2 = nt.nodes.new("ShaderNodeMix")
    mix_p2.location = (40, 160)
    mix_p2.data_type = "RGBA"
    mix_p2.inputs[7].default_value = _rgba(acc_rgb)
    nt.links.new(ramp_acc.outputs["Color"], mix_p2.inputs["Factor"])
    nt.links.new(mix_p1.outputs[2], mix_p2.inputs[6])

    # Prussian shadow AO cavity enrichment
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (40, 380)
    ao.samples = 8
    ao.inputs["Distance"].default_value = 0.06

    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.location = (280, 220)
    mix_ao.data_type = "RGBA"
    mix_ao.inputs[6].default_value = (shad_rgb[0] * 0.45, shad_rgb[1] * 0.50, min(1.0, shad_rgb[2] * 0.75 + 0.015), 1.0)
    nt.links.new(ao.outputs["AO"], mix_ao.inputs["Factor"])
    nt.links.new(mix_p2.outputs[2], mix_ao.inputs[7])
    nt.links.new(mix_ao.outputs[2], bsdf.inputs["Base Color"])

    # Stroke-coupled roughness: flat knife scrape sleeker, paint ridge drier
    r_map = nt.nodes.new("ShaderNodeMapRange")
    r_map.location = (180, -60)
    r_map.inputs["From Min"].default_value = 0.15
    r_map.inputs["From Max"].default_value = 0.85
    r_map.inputs["To Min"].default_value = max(0.10, float(roughness) - 0.16)
    r_map.inputs["To Max"].default_value = min(0.95, float(roughness) + 0.18)
    nt.links.new(vor.outputs["Distance"], r_map.inputs["Value"])
    nt.links.new(r_map.outputs["Result"], bsdf.inputs["Roughness"])

    # Combined impasto ridge + bristle bump
    math_b = nt.nodes.new("ShaderNodeMath")
    math_b.location = (40, -240)
    math_b.operation = "MULTIPLY_ADD"
    math_b.inputs[1].default_value = 0.65
    nt.links.new(vor.outputs["Distance"], math_b.inputs[0])
    nt.links.new(n_bristle.outputs["Fac"], math_b.inputs[2])

    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.location = (260, -240)
    bmp.inputs["Strength"].default_value = 0.24
    bmp.inputs["Distance"].default_value = 0.0024
    nt.links.new(math_b.outputs["Value"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])

    if emission is not None and emission_strength > 0.0:
        bsdf.inputs["Emission Color"].default_value = _rgba(emission)
        bsdf.inputs["Emission Strength"].default_value = float(emission_strength)

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_cel_mat(
    name: str,
    lit_color: Sequence[float],
    shadow_color: Sequence[float],
    rim_color: Optional[Sequence[float]] = None,
    light_dir: Sequence[float] = (-0.52, -0.58, 0.62),
    rim_strength: float = 0.42,
) -> bpy.types.Material:
    """Cycles-native GPU cel/PBR hybrid shader using dot(Normal, LightDir) ramp (ZERO ShaderToRGB)."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    lit_rgb = _clamp_rgb(lit_color)
    shd_rgb = _clamp_rgb(shadow_color)
    mid_rgb = (
        0.55 * lit_rgb[0] + 0.45 * shd_rgb[0],
        0.55 * lit_rgb[1] + 0.45 * shd_rgb[1],
        0.55 * lit_rgb[2] + 0.45 * shd_rgb[2],
    )
    if rim_color is None:
        rim_rgb = (
            min(1.0, lit_rgb[0] * 1.25 + 0.14),
            min(1.0, lit_rgb[1] * 1.25 + 0.14),
            min(1.0, lit_rgb[2] * 1.25 + 0.18),
        )
    else:
        rim_rgb = _clamp_rgb(rim_color)

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (740, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (420, 0)
    bsdf.inputs["Roughness"].default_value = 0.68
    bsdf.inputs["Metallic"].default_value = 0.05
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.22

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-560, 180)

    ld = Vector(light_dir).normalized()
    dot_n = nt.nodes.new("ShaderNodeVectorMath")
    dot_n.location = (-340, 180)
    dot_n.operation = "DOT_PRODUCT"
    dot_n.inputs[1].default_value = (ld.x, ld.y, ld.z)
    nt.links.new(geom.outputs["Normal"], dot_n.inputs[0])

    # Remap [-1, 1] -> [0, 1]
    remap = nt.nodes.new("ShaderNodeMapRange")
    remap.location = (-140, 180)
    remap.inputs["From Min"].default_value = -0.35
    remap.inputs["From Max"].default_value = 0.85
    nt.links.new(dot_n.outputs["Value"], remap.inputs["Value"])

    # Crisp 3-stop cel shading ramp
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (80, 200)
    ramp.color_ramp.interpolation = "LINEAR"
    el0 = ramp.color_ramp.elements[0]
    el0.position = 0.36
    el0.color = _rgba(shd_rgb)
    el1 = ramp.color_ramp.elements[1]
    el1.position = 0.56
    el1.color = _rgba(lit_rgb)
    el_mid = ramp.color_ramp.elements.new(0.45)
    el_mid.color = _rgba(mid_rgb)
    nt.links.new(remap.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    # Direction-masked Fresnel rim highlight
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.location = (-340, -140)
    lw.inputs["Blend"].default_value = 0.26

    rim_ramp = nt.nodes.new("ShaderNodeValToRGB")
    rim_ramp.location = (-120, -140)
    rim_ramp.color_ramp.elements[0].position = 0.62
    rim_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    rim_ramp.color_ramp.elements[1].position = 0.84
    rim_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(lw.outputs["Facing"], rim_ramp.inputs["Fac"])

    rim_mask = nt.nodes.new("ShaderNodeMath")
    rim_mask.location = (120, -140)
    rim_mask.operation = "MULTIPLY"
    nt.links.new(rim_ramp.outputs["Color"], rim_mask.inputs[0])
    nt.links.new(remap.outputs["Result"], rim_mask.inputs[1])

    # Subtle stylized cel self-illumination + bright rim
    mix_em = nt.nodes.new("ShaderNodeMix")
    mix_em.location = (220, -20)
    mix_em.data_type = "RGBA"
    mix_em.inputs[7].default_value = _rgba(rim_rgb)
    nt.links.new(rim_mask.outputs["Value"], mix_em.inputs["Factor"])
    nt.links.new(ramp.outputs["Color"], mix_em.inputs[6])
    nt.links.new(mix_em.outputs[2], bsdf.inputs["Emission Color"])

    em_str = nt.nodes.new("ShaderNodeMath")
    em_str.location = (240, -240)
    em_str.operation = "MULTIPLY_ADD"
    em_str.inputs[1].default_value = float(rim_strength)
    em_str.inputs[2].default_value = 0.10
    nt.links.new(rim_mask.outputs["Value"], em_str.inputs[0])
    nt.links.new(em_str.outputs["Value"], bsdf.inputs["Emission Strength"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_style_mat(
    name: str,
    base_color: Sequence[float],
    style: str = "arcane",
    metallic: float = 0.0,
    roughness: float = 0.42,
    accent_color: Optional[Sequence[float]] = None,
    shadow_color: Optional[Sequence[float]] = None,
    rim_color: Optional[Sequence[float]] = None,
    emission: Optional[Sequence[float]] = None,
    emission_strength: float = 0.0,
    coat: float = 0.0,
    brush_scale: float = 18.0,
) -> bpy.types.Material:
    """Unified style dispatcher creating PBR, Impasto (Arcane), or Cel material."""
    st = (style or "arcane").lower()
    full_name = f"{name}_{st}"
    if emission is not None and emission_strength >= 1.2:
        return make_pbr_mat(
            full_name,
            base_color=base_color,
            metallic=metallic,
            roughness=roughness,
            emission=emission,
            emission_strength=emission_strength,
            coat=coat,
            bump_strength=0.02,
            ao_darken=0.0,
        )
    if st == "pbr":
        return make_pbr_mat(
            full_name,
            base_color=base_color,
            metallic=metallic,
            roughness=roughness,
            emission=emission,
            emission_strength=emission_strength,
            coat=coat,
        )
    if st == "cel":
        b_rgb = _clamp_rgb(base_color)
        shd = shadow_color if shadow_color is not None else (b_rgb[0] * 0.36, b_rgb[1] * 0.40, min(1.0, b_rgb[2] * 0.56 + 0.02))
        mat = make_cel_mat(full_name, lit_color=b_rgb, shadow_color=shd, rim_color=rim_color)
        if emission is not None and emission_strength > 0.0:
            bsdf = mat.node_tree.nodes.get("Principled BSDF")
            if bsdf is not None:
                bsdf.inputs["Emission Color"].default_value = _rgba(emission)
                bsdf.inputs["Emission Strength"].default_value = float(emission_strength)
        return mat
    return make_impasto_mat(
        full_name,
        base_color=base_color,
        accent_color=accent_color,
        metallic=metallic,
        roughness=roughness,
        brush_scale=brush_scale,
        emission=emission,
        emission_strength=emission_strength,
    )


def make_vinyl_mat(
    name: str,
    tint_rgb: Sequence[float] = (0.015, 0.018, 0.024),
    kintsugi_rgb: Optional[Sequence[float]] = None,
    groove_ring_rgb: Optional[Sequence[float]] = None,
) -> bpy.types.Material:
    """Procedural anisotropic 12-inch vinyl record shader with concentric micro-grooves."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (660, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (340, 0)
    bsdf.inputs["Base Color"].default_value = _rgba(tint_rgb)
    bsdf.inputs["Metallic"].default_value = 0.08
    bsdf.inputs["Roughness"].default_value = 0.22
    if "Anisotropic" in bsdf.inputs:
        bsdf.inputs["Anisotropic"].default_value = 0.78
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.62
        bsdf.inputs["Coat Roughness"].default_value = 0.08

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-700, 0)

    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.location = (-440, -140)
    wave.wave_type = "RINGS"
    wave.rings_direction = "Z"
    wave.inputs["Scale"].default_value = 68.0
    wave.inputs["Distortion"].default_value = 0.0
    nt.links.new(tc.outputs["Object"], wave.inputs["Vector"])

    # Concentric groove micro-bump + subtle track-band roughness modulation
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.location = (80, -220)
    bmp.inputs["Strength"].default_value = 0.16
    bmp.inputs["Distance"].default_value = 0.0005
    nt.links.new(wave.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])

    rmap = nt.nodes.new("ShaderNodeMapRange")
    rmap.location = (-140, -80)
    rmap.inputs["To Min"].default_value = 0.16
    rmap.inputs["To Max"].default_value = 0.30
    nt.links.new(wave.outputs["Fac"], rmap.inputs["Value"])
    nt.links.new(rmap.outputs["Result"], bsdf.inputs["Roughness"])

    if kintsugi_rgb is not None:
        vor = nt.nodes.new("ShaderNodeTexVoronoi")
        vor.location = (-440, 220)
        vor.feature = "DISTANCE_TO_EDGE"
        vor.inputs["Scale"].default_value = 24.0
        nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])

        cr = nt.nodes.new("ShaderNodeValToRGB")
        cr.location = (-180, 220)
        cr.color_ramp.elements[0].position = 0.0
        cr.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
        cr.color_ramp.elements[1].position = 0.018
        cr.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
        nt.links.new(vor.outputs["Distance"], cr.inputs["Fac"])

        mix_c = nt.nodes.new("ShaderNodeMix")
        mix_c.location = (80, 180)
        mix_c.data_type = "RGBA"
        mix_c.inputs[6].default_value = _rgba(tint_rgb)
        mix_c.inputs[7].default_value = _rgba(kintsugi_rgb)
        nt.links.new(cr.outputs["Color"], mix_c.inputs["Factor"])
        nt.links.new(mix_c.outputs[2], bsdf.inputs["Base Color"])

        mul_e = nt.nodes.new("ShaderNodeMath")
        mul_e.location = (80, 40)
        mul_e.operation = "MULTIPLY"
        mul_e.inputs[1].default_value = 2.8
        nt.links.new(cr.outputs["Color"], mul_e.inputs[0])
        bsdf.inputs["Emission Color"].default_value = _rgba(kintsugi_rgb)
        nt.links.new(mul_e.outputs["Value"], bsdf.inputs["Emission Strength"])
    elif groove_ring_rgb is not None:
        bsdf.inputs["Emission Color"].default_value = _rgba(groove_ring_rgb)
        bsdf.inputs["Emission Strength"].default_value = 0.06

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _sanitize_ascii(text: str) -> str:
    """Guarantee safe ASCII glyphs (prevents missing-glyph boxes in built-in fonts)."""
    cleaned = (
        str(text or "")
        .replace("\u2153", " 33")
        .replace("\u00b7", " - ")
        .replace("\u2022", " - ")
        .replace("\u2014", "-")
        .replace("\u2013", "-")
    )
    return "".join(ch if 32 <= ord(ch) <= 126 else " " for ch in cleaned).strip()


def make_anti_washout_plaque(
    name: str,
    label_top: str,
    label_bottom: str,
    loc: Sequence[float],
    rot_euler: Sequence[float],
    width: float,
    height: float,
    col: Optional[bpy.types.Collection] = None,
    accent_rgb: Sequence[float] = (0.95, 0.72, 0.35),
) -> bpy.types.Object:
    """Build an anti-washout dark nameplate (`albedo=0.008, R=0.72, Spec=0.02`) with crisp ASCII embossing.

    Uses Blender's built-in vector font (zero external font/PIL dependencies, infinite 2K crispness,
    calibrated low-bloom emission so AgX never washes out characters).
    """
    parent_empty = bpy.data.objects.new(name, None)
    parent_empty.empty_display_type = "PLAIN_AXES"
    parent_empty.empty_display_size = 0.015
    parent_empty.location = tuple(float(v) for v in loc)
    parent_empty.rotation_euler = tuple(float(v) for v in rot_euler)
    _link_object(parent_empty, col)

    # 1. Anti-washout dark obsidian backing plate (albedo 0.008, roughness 0.72, specular 0.02)
    m_back = bpy.data.materials.get(f"{name}_PlateDark") or bpy.data.materials.new(f"{name}_PlateDark")
    m_back.use_nodes = True
    nt = m_back.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.008, 0.008, 0.010, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.72
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.02
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    # 2. Glowing trim frame & calibrated ASCII text materials
    m_frame = make_pbr_mat(
        f"{name}_Frame",
        base_color=accent_rgb,
        metallic=0.75,
        roughness=0.30,
        emission=accent_rgb,
        emission_strength=0.65,
        ao_darken=0.0,
    )
    m_txt_top = make_pbr_mat(
        f"{name}_TxtTop",
        base_color=(0.96, 0.94, 0.88),
        roughness=0.55,
        emission=(
            min(1.0, 0.55 + 0.45 * float(accent_rgb[0])),
            min(1.0, 0.55 + 0.45 * float(accent_rgb[1])),
            min(1.0, 0.52 + 0.45 * float(accent_rgb[2])),
        ),
        emission_strength=1.45,
        ao_darken=0.0,
    )
    m_txt_bot = make_pbr_mat(
        f"{name}_TxtBot",
        base_color=accent_rgb,
        roughness=0.55,
        emission=accent_rgb,
        emission_strength=1.05,
        ao_darken=0.0,
    )

    plate = add_beveled_box(
        f"{name}_Backing",
        loc=(0.0, 0.0, 0.0),
        size=(width, height, 0.006),
        bevel_width=0.0015,
        bevel_segments=2,
        mat=m_back,
        col=col,
    )
    plate.parent = parent_empty

    # Perimeter accent bars
    t_bar = max(0.0018, min(width, height) * 0.065)
    for tag, b_loc, b_sz in (
        ("TopBar", (0.0, height * 0.5 - t_bar * 0.5, 0.0024), (width, t_bar, 0.0026)),
        ("BotBar", (0.0, -height * 0.5 + t_bar * 0.5, 0.0024), (width, t_bar, 0.0026)),
        ("LeftBar", (-width * 0.5 + t_bar * 0.5, 0.0, 0.0024), (t_bar, height, 0.0026)),
        ("RightBar", (width * 0.5 - t_bar * 0.5, 0.0, 0.0024), (t_bar, height, 0.0026)),
    ):
        bar = add_beveled_box(
            f"{name}_{tag}",
            loc=b_loc,
            size=b_sz,
            bevel_width=0.0005,
            bevel_segments=1,
            mat=m_frame,
            col=col,
        )
        bar.parent = parent_empty

    # Divider hairline
    div = add_beveled_box(
        f"{name}_Divider",
        loc=(0.0, -height * 0.06, 0.0033),
        size=(width * 0.78, max(0.0009, height * 0.025), 0.0010),
        bevel_width=0.0002,
        bevel_segments=1,
        mat=m_frame,
        col=col,
    )
    div.parent = parent_empty

    # Embossed built-in ASCII text lines
    top_s = _sanitize_ascii(label_top) or "VINYL DECK"
    bot_s = _sanitize_ascii(label_bottom) or "LP 33"

    def _add_line(tag: str, txt: str, y_off: float, target_h: float, mat_use: bpy.types.Material) -> None:
        fc = bpy.data.curves.new(f"{name}_{tag}", type="FONT")
        fc.body = txt
        fc.align_x = "CENTER"
        fc.align_y = "CENTER"
        fc.extrude = 0.0006
        fc.bevel_depth = 0.00012
        # Fit width safely inside 84% of plaque width
        est_char_w = 0.62
        max_size_w = (width * 0.84) / max(1.0, len(txt) * est_char_w)
        fc.size = min(target_h, max_size_w)
        fc.space_character = 1.08
        fo = bpy.data.objects.new(f"{name}_{tag}", fc)
        fo.location = (0.0, y_off, 0.0035)
        _assign_mat(fo, mat_use)
        _link_object(fo, col)
        fo.parent = parent_empty

    _add_line("TopText", top_s, height * 0.17, height * 0.34, m_txt_top)
    _add_line("BotText", bot_s, -height * 0.25, height * 0.24, m_txt_bot)
    return parent_empty


# ---------------------------------------------------------------------------
# 4. Locked Camera, Blender 5.3 Render Pipeline & 3-Layer Light Linking
# ---------------------------------------------------------------------------

def setup_locked_camera(
    scene: bpy.types.Scene,
    mode: str = "hero",
    col: Optional[bpy.types.Collection] = None,
) -> bpy.types.Object:
    """Configure the locked spatial-contract camera (`hero`, `turntable_closeup`, `wide_stage`, `backdrop_showcase`)."""
    cam_name = "CAM_LOCKED_HERO"
    cam_obj = bpy.data.objects.get(cam_name)
    if cam_obj is None or cam_obj.type != "CAMERA":
        cam_data = bpy.data.cameras.new(cam_name)
        cam_obj = bpy.data.objects.new(cam_name, cam_data)
        _link_object(cam_obj, col)
    else:
        cam_data = cam_obj.data

    cam_data.type = "PERSP"
    cam_data.sensor_width = HERO_CAM_SENSOR_MM
    cam_data.sensor_fit = "HORIZONTAL"
    cam_data.clip_start = 0.02
    cam_data.clip_end = 200.0
    cam_data.dof.use_dof = True

    m = (mode or "hero").lower()
    if m == "turntable_closeup":
        loc = Vector((0.0, -0.78, 0.49))
        tgt = Vector((0.0, 0.01, 0.095))
        cam_obj.location = loc
        cam_obj.rotation_euler = (tgt - loc).to_track_quat("-Z", "Y").to_euler()
        cam_data.lens = 38.0
        cam_data.dof.focus_distance = float((tgt - loc).length)
        cam_data.dof.aperture_fstop = 5.0
    elif m == "wide_stage":
        loc = Vector((0.0, -0.96, 0.64))
        tgt = Vector((0.0, 0.04, 0.04))
        cam_obj.location = loc
        cam_obj.rotation_euler = (tgt - loc).to_track_quat("-Z", "Y").to_euler()
        cam_data.lens = 32.0
        cam_data.dof.focus_distance = float((tgt - loc).length)
        cam_data.dof.aperture_fstop = 5.0
    elif m == "backdrop_showcase":
        loc = Vector((0.0, -0.82, 0.56))
        tgt = Vector((0.0, 1.85, 0.52))
        cam_obj.location = loc
        cam_obj.rotation_euler = (tgt - loc).to_track_quat("-Z", "Y").to_euler()
        cam_data.lens = 30.0
        cam_data.dof.focus_distance = 2.4
        cam_data.dof.aperture_fstop = 5.6
    else:
        cam_obj.location = HERO_CAM_LOC
        cam_obj.rotation_mode = "XYZ"
        cam_obj.rotation_euler = tuple(math.radians(a) for a in HERO_CAM_ROT_DEG)
        cam_data.lens = HERO_CAM_LENS_MM
        cam_data.dof.focus_distance = 0.95
        cam_data.dof.aperture_fstop = HERO_CAM_FSTOP

    scene.camera = cam_obj
    return cam_obj


def _configure_cycles_device(scene: bpy.types.Scene, device: str = "AUTO") -> str:
    req = (device or "AUTO").upper()
    if req == "CPU":
        scene.cycles.device = "CPU"
        if hasattr(scene.cycles, "denoising_use_gpu"):
            scene.cycles.denoising_use_gpu = False
        return "CPU"

    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        candidates = ["OPTIX", "CUDA"] if req == "AUTO" else [req]
        for backend in candidates:
            try:
                prefs.compute_device_type = backend
                prefs.get_devices()
                gpu_devs = [d for d in prefs.devices if d.type != "CPU"]
                if gpu_devs:
                    for d in prefs.devices:
                        d.use = d.type != "CPU"
                    scene.cycles.device = "GPU"
                    if hasattr(scene.cycles, "denoising_use_gpu"):
                        scene.cycles.denoising_use_gpu = True
                    return backend
            except Exception:
                continue
    except Exception:
        pass

    scene.cycles.device = "CPU"
    if hasattr(scene.cycles, "denoising_use_gpu"):
        scene.cycles.denoising_use_gpu = False
    return "CPU"


def _setup_blender53_compositor(scene: bpy.types.Scene, style: str) -> None:
    """Wire Blender 5.3+ compositor (`scene.compositing_node_group` + `NodeGroupOutput`)."""
    st = (style or "arcane").lower()
    ng_name = f"Modular3Layer_Comp_{st}"
    old = bpy.data.node_groups.get(ng_name)
    if old is not None:
        bpy.data.node_groups.remove(old)

    ng = bpy.data.node_groups.new(ng_name, "CompositorNodeTree")
    ng.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    if hasattr(scene, "compositing_node_group"):
        scene.compositing_node_group = ng

    rl = ng.nodes.new("CompositorNodeRLayers")
    rl.location = (-560, 0)
    cur_sock = rl.outputs["Image"]

    if st == "arcane":
        kuw = ng.nodes.new("CompositorNodeKuwahara")
        kuw.location = (-280, -140)
        kuw.inputs["Type"].default_value = "Anisotropic"
        kuw.inputs["Size"].default_value = 2.2
        kuw.inputs["Uniformity"].default_value = 4
        kuw.inputs["Sharpness"].default_value = 0.70
        kuw.inputs["Eccentricity"].default_value = 1.25
        kuw.inputs["High Precision"].default_value = True

        mix = ng.nodes.new("ShaderNodeMix")
        mix.location = (-20, 20)
        mix.data_type = "RGBA"
        mix.blend_type = "MIX"
        mix.clamp_factor = True
        mix.inputs["Factor"].default_value = 0.30

        ng.links.new(cur_sock, kuw.inputs["Image"])
        ng.links.new(cur_sock, mix.inputs[6])
        ng.links.new(kuw.outputs["Image"], mix.inputs[7])
        cur_sock = mix.outputs[2]

        gl = ng.nodes.new("CompositorNodeGlare")
        gl.location = (240, 20)
        gl.inputs["Type"].default_value = "Fog Glow"
        gl.inputs["Quality"].default_value = "High"
        gl.inputs["Threshold"].default_value = 1.80
        gl.inputs["Size"].default_value = 0.65
        gl.inputs["Strength"].default_value = 0.18
        ng.links.new(cur_sock, gl.inputs["Image"])
        cur_sock = gl.outputs["Image"]
    elif st == "cel":
        gl = ng.nodes.new("CompositorNodeGlare")
        gl.location = (180, 20)
        gl.inputs["Type"].default_value = "Bloom"
        gl.inputs["Quality"].default_value = "High"
        gl.inputs["Threshold"].default_value = 1.85
        gl.inputs["Strength"].default_value = 0.16
        gl.inputs["Size"].default_value = 6.0
        ng.links.new(cur_sock, gl.inputs["Image"])
        cur_sock = gl.outputs["Image"]
    else:
        gl = ng.nodes.new("CompositorNodeGlare")
        gl.location = (180, 20)
        gl.inputs["Type"].default_value = "Fog Glow"
        gl.inputs["Quality"].default_value = "High"
        gl.inputs["Threshold"].default_value = 2.20
        gl.inputs["Size"].default_value = 0.65
        gl.inputs["Strength"].default_value = 0.14
        ng.links.new(cur_sock, gl.inputs["Image"])
        cur_sock = gl.outputs["Image"]

    out = ng.nodes.new("NodeGroupOutput")
    out.location = (520, 20)
    ng.links.new(cur_sock, out.inputs[0])


def _setup_arcane_freestyle(scene: bpy.types.Scene, enabled: bool) -> None:
    vl = scene.view_layers[0]
    scene.render.use_freestyle = bool(enabled)
    vl.use_freestyle = bool(enabled)
    if not enabled:
        return

    scene.render.line_thickness_mode = "ABSOLUTE"
    scene.render.line_thickness = 1.0
    fs = vl.freestyle_settings
    fs.mode = "EDITOR"
    fs.crease_angle = math.radians(142.0)
    fs.use_culling = True
    fs.use_smoothness = True

    for old_ls in list(fs.linesets):
        fs.linesets.remove(old_ls)

    ls = fs.linesets.new("ArcaneCharcoalInk")
    ls.select_silhouette = True
    ls.select_contour = True
    ls.select_crease = True
    ls.select_border = True
    ls.select_external_contour = True
    ls.select_edge_mark = False
    ls.select_material_boundary = False

    # Keep distant backdrop skies free of ink outlines if a Backdrop collection exists
    bg_col = next(
        (c for c in bpy.data.collections if "backdrop" in c.name.lower() or c.name == "FS_EXCLUDE"),
        None,
    )
    if bg_col is not None:
        ls.select_by_collection = True
        ls.collection = bg_col
        ls.collection_negation = "EXCLUSIVE"

    st = ls.linestyle
    st.color = (0.015, 0.020, 0.042)
    st.alpha = 0.62
    st.thickness = 1.15
    st.caps = "ROUND"
    st.use_chaining = True
    st.use_length_min = True
    st.length_min = 8.0

    tm = st.thickness_modifiers.new("CharcoalTaper", "ALONG_STROKE")
    tm.blend = "MULTIPLY"
    tm.mapping = "CURVE"
    tm.influence = 0.80
    pts = tm.curve.curves[0].points
    pts[0].location = (0.0, 0.16)
    pts[1].location = (1.0, 0.16)
    pts.new(0.20, 1.0)
    pts.new(0.80, 1.0)
    tm.curve.update()

    am = st.alpha_modifiers.new("CharcoalBreak", "NOISE")
    am.blend = "MULTIPLY"
    am.amplitude = 0.60
    am.period = 24.0
    am.seed = 42
    am.influence = 0.68


def setup_render(
    scene: bpy.types.Scene,
    style: str = "arcane",
    width: int = 1280,
    height: int = 720,
    samples: int = 48,
    device: str = "AUTO",
) -> str:
    """Configure Cycles + AgX + Blender 5.3 compositor & optional Freestyle for `pbr` / `arcane` / `cel`."""
    st = (style or "arcane").lower()
    scene.render.engine = "CYCLES"
    active_backend = _configure_cycles_device(scene, device=device)

    scene.cycles.samples = int(samples)
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.018
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 6
    scene.cycles.volume_bounces = 1
    scene.cycles.transparent_max_bounces = 16
    scene.cycles.sample_clamp_direct = 0.0
    scene.cycles.sample_clamp_indirect = 8.0

    if hasattr(scene.render, "compositor_device"):
        scene.render.compositor_device = "CPU"

    scene.render.resolution_x = int(width)
    scene.render.resolution_y = int(height)
    scene.render.resolution_percentage = 100
    scene.render.fps = 30
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "8"

    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    scene.view_settings.exposure = -0.10 if st != "cel" else 0.05

    _setup_blender53_compositor(scene, st)
    _setup_arcane_freestyle(scene, enabled=(st == "arcane"))
    return active_backend


_MOOD_PRESETS: Dict[str, Dict[str, Tuple[float, float, float]]] = {
    "warm_gold": {
        "world": (0.018, 0.022, 0.042),
        "key": (1.00, 0.85, 0.64),
        "rim": (0.45, 0.76, 1.00),
        "fill": (0.85, 0.78, 0.70),
        "accent": (1.00, 0.62, 0.25),
    },
    "cyber_cold": {
        "world": (0.008, 0.016, 0.036),
        "key": (0.76, 0.90, 1.00),
        "rim": (0.20, 0.78, 1.00),
        "fill": (0.48, 0.62, 0.92),
        "accent": (1.00, 0.34, 0.42),
    },
    "crimson_noir": {
        "world": (0.016, 0.008, 0.014),
        "key": (1.00, 0.86, 0.74),
        "rim": (1.00, 0.22, 0.34),
        "fill": (0.46, 0.34, 0.56),
        "accent": (1.00, 0.48, 0.16),
    },
    "jade_dawn": {
        "world": (0.012, 0.024, 0.032),
        "key": (0.98, 0.92, 0.80),
        "rim": (0.36, 0.86, 0.82),
        "fill": (0.64, 0.76, 0.82),
        "accent": (0.98, 0.76, 0.42),
    },
}


def setup_3layer_lighting(
    scene: bpy.types.Scene,
    mood: str = "warm_gold",
    style: str = "arcane",
    turntable_col: Optional[bpy.types.Collection] = None,
    stage_col: Optional[bpy.types.Collection] = None,
    backdrop_col: Optional[bpy.types.Collection] = None,
) -> bpy.types.Collection:
    """Configure mood world + 3-layer Light Linking hierarchy (Hero > Stage > Backdrop)."""
    pal = _MOOD_PRESETS.get((mood or "warm_gold").lower(), _MOOD_PRESETS["warm_gold"])
    l_col = ensure_collection("00_Studio_Lighting")

    # Calibrated atmospheric world
    world = bpy.data.worlds.get("Modular3Layer_World") or bpy.data.worlds.new("Modular3Layer_World")
    scene.world = world
    world.use_nodes = True
    wnt = world.node_tree
    wnt.nodes.clear()
    wout = wnt.nodes.new("ShaderNodeOutputWorld")
    wbg = wnt.nodes.new("ShaderNodeBackground")
    wbg.inputs["Color"].default_value = _rgba(pal["world"])
    wbg.inputs["Strength"].default_value = 0.55 if style != "cel" else 0.75
    wnt.links.new(wbg.outputs["Background"], wout.inputs["Surface"])

    def _area(name: str, loc, tgt, energy: float, color, size: float, link_col=None):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = float(energy)
        ld.color = tuple(float(c) for c in color)
        ld.size = float(size)
        lo = bpy.data.objects.new(name, ld)
        lo.location = tuple(float(v) for v in loc)
        lo.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        _link_object(lo, l_col)
        if link_col is not None and hasattr(lo, "light_linking"):
            try:
                lo.light_linking.receiver_collection = link_col
            except Exception:
                pass
        return lo

    # Global architectural base lighting (illuminates turntable + stage + backdrop cohesively)
    _area("L_Global_Key", (-0.85, -0.95, 1.15), (0.0, 0.0, 0.08), 32.0, pal["key"], 0.65)
    _area("L_Global_Rim", (0.95, 0.75, 0.82), (0.0, 0.0, 0.10), 26.0, pal["rim"], 0.72)
    _area("L_Global_Fill", (0.12, -1.10, 0.45), (0.0, 0.0, 0.05), 8.5, pal["fill"], 0.85)

    # Dedicated Light-Linked Hero Turntable boost so the platter & silhouette command attention
    if turntable_col is not None:
        _area("L_Hero_KeyBoost", (-0.52, -0.58, 0.68), (0.0, 0.0, 0.095), 14.0, pal["key"], 0.34, link_col=turntable_col)
        _area("L_Hero_RimBoost", (0.58, 0.48, 0.52), (0.0, 0.0, 0.105), 12.0, pal["accent"], 0.36, link_col=turntable_col)

    # Subtle Stage grazing fill (keeps stage props readable yet subordinate to Hero)
    if stage_col is not None:
        _area("L_Stage_Graze", (0.72, -0.68, 0.52), (0.0, 0.05, 0.02), 7.5, pal["fill"], 0.55, link_col=stage_col)

    # Soft Backdrop atmospheric wash (prevent pitch-black silhouette collapse without washing foreground)
    if backdrop_col is not None:
        _area("L_Backdrop_Atmo", (0.0, 0.45, 1.65), (0.0, 2.40, 0.55), 55.0, pal["rim"], 2.20, link_col=backdrop_col)

    return l_col
