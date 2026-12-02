"""Pure-procedural bmesh geometry primitives and AgX-calibrated Cycles PBR shaders.

Zero external texture dependencies: all surfaces combine procedural noise/wave
variation, Ambient Occlusion crevice darkening, tight Pointiness edge wear
(>0.545 so flat faces never wash out), roughness variation, and Cycles Shader Bevel.
"""

from __future__ import annotations

import math
from typing import Iterable, Sequence

import bmesh
import bpy
from mathutils import Matrix, Vector

_ACTIVE_COL = None


def set_collection(col) -> None:
    """Set the target Blender Collection for newly created objects."""
    global _ACTIVE_COL
    _ACTIVE_COL = col


def get_collection():
    return _ACTIVE_COL or bpy.context.scene.collection


# ====================================================================== PBR Shader Builders
def fresh_material(name: str):
    """Create or reset a Cycles Principled BSDF material node tree."""
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    p = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(p.outputs["BSDF"], out.inputs["Surface"])
    return m, nt, nt.nodes, nt.links, p


def add_ao_weather(
    nt,
    nodes,
    links,
    base_col_sock,
    principled,
    *,
    ao_dist: float = 0.055,
    ao_amt: float = 0.72,
    edge_wear: float = 0.08,
    rough_sock=None,
    rough_val: float = 0.35,
    shader_bevel: float = 0.0014,
    normal_in=None,
) -> None:
    """Layer AO crevice darkening, tight sharp-edge wear, roughness micro-variation, and Shader Bevel."""
    tc = nodes.new("ShaderNodeTexCoord")
    geom = nodes.new("ShaderNodeNewGeometry")
    col = base_col_sock

    # 1. AO crevice darkening (power=2.0 gives crisp dark joints under miniature trim)
    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 12
    ao.inputs["Distance"].default_value = ao_dist
    links.new(col, ao.inputs["Color"])
    ao_pow = nodes.new("ShaderNodeMath")
    ao_pow.operation = "POWER"
    ao_pow.inputs[1].default_value = 2.0
    links.new(ao.outputs["AO"], ao_pow.inputs[0])

    ao_dark = nodes.new("ShaderNodeMix")
    ao_dark.data_type = "RGBA"
    ao_dark.blend_type = "MULTIPLY"
    ao_dark.inputs["Factor"].default_value = ao_amt
    links.new(col, ao_dark.inputs[6])
    ao_rgb = nodes.new("ShaderNodeCombineColor")
    links.new(ao_pow.outputs[0], ao_rgb.inputs[0])
    links.new(ao_pow.outputs[0], ao_rgb.inputs[1])
    links.new(ao_pow.outputs[0], ao_rgb.inputs[2])
    links.new(ao_rgb.outputs[0], ao_dark.inputs[7])
    col = ao_dark.outputs[2]

    # 2. Tight Pointiness edge wear (>0.545 avoids washing out flat faces)
    if edge_wear > 0.0:
        ew = nodes.new("ShaderNodeMapRange")
        ew.clamp = True
        ew.inputs["From Min"].default_value = 0.545
        ew.inputs["From Max"].default_value = 0.60
        ew.inputs["To Min"].default_value = 0.0
        ew.inputs["To Max"].default_value = edge_wear
        links.new(geom.outputs["Pointiness"], ew.inputs["Value"])
        mx_e = nodes.new("ShaderNodeMix")
        mx_e.data_type = "RGBA"
        links.new(ew.outputs["Result"], mx_e.inputs["Factor"])
        links.new(col, mx_e.inputs[6])
        mx_e.inputs[7].default_value = (0.34, 0.33, 0.31, 1.0)
        col = mx_e.outputs[2]

    links.new(col, principled.inputs["Base Color"])

    # 3. Roughness micro-variation
    if rough_sock is None:
        nz_r = nodes.new("ShaderNodeTexNoise")
        nz_r.inputs["Scale"].default_value = 42.0
        nz_r.inputs["Detail"].default_value = 6.0
        links.new(tc.outputs["Object"], nz_r.inputs["Vector"])
        rm = nodes.new("ShaderNodeMapRange")
        rm.clamp = True
        rm.inputs["To Min"].default_value = max(0.05, rough_val - 0.10)
        rm.inputs["To Max"].default_value = min(0.96, rough_val + 0.14)
        links.new(nz_r.outputs["Fac"], rm.inputs["Value"])
        links.new(rm.outputs["Result"], principled.inputs["Roughness"])
    else:
        links.new(rough_sock, principled.inputs["Roughness"])

    # 4. Cycles Shader Bevel normal (catches rim highlights on thin miniature bevels)
    if shader_bevel > 0.0:
        bv = nodes.new("ShaderNodeBevel")
        bv.samples = 4
        bv.inputs["Radius"].default_value = shader_bevel
        if normal_in is not None:
            links.new(normal_in, bv.inputs["Normal"])
        links.new(bv.outputs["Normal"], principled.inputs["Normal"])
    elif normal_in is not None:
        links.new(normal_in, principled.inputs["Normal"])


def proc_pbr(
    name: str,
    color: tuple[float, float, float],
    *,
    rough: float = 0.55,
    metal: float = 0.0,
    noise: float = 0.16,
    nscale: float = 55.0,
    bump: float = 0.18,
    coat: float = 0.0,
    coat_rough: float = 0.14,
    em: tuple[float, float, float] | None = None,
    ems: float = 0.0,
    ao_dist: float = 0.05,
    ao_amt: float = 0.68,
    edge_wear: float = 0.12,
    shader_bevel: float = 0.0012,
):
    """Build an AgX-calibrated procedural PBR material with AO, noise, bump, and bevel."""
    m, nt, N, L, p = fresh_material(name)
    tc = N.new("ShaderNodeTexCoord")
    nz = N.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = nscale
    nz.inputs["Detail"].default_value = 8.0
    nz.inputs["Roughness"].default_value = 0.65
    L.new(tc.outputs["Object"], nz.inputs["Vector"])

    ramp = N.new("ShaderNodeMapRange")
    ramp.inputs["To Min"].default_value = 1.0 - noise
    ramp.inputs["To Max"].default_value = 1.0 + noise
    L.new(nz.outputs["Fac"], ramp.inputs["Value"])

    mul = N.new("ShaderNodeMix")
    mul.data_type = "RGBA"
    mul.blend_type = "MULTIPLY"
    mul.inputs["Factor"].default_value = 1.0
    mul.inputs[6].default_value = (*color, 1.0)
    cv = N.new("ShaderNodeCombineColor")
    L.new(ramp.outputs["Result"], cv.inputs[0])
    L.new(ramp.outputs["Result"], cv.inputs[1])
    L.new(ramp.outputs["Result"], cv.inputs[2])
    L.new(cv.outputs[0], mul.inputs[7])

    bp = N.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = bump
    bp.inputs["Distance"].default_value = 0.0012
    L.new(nz.outputs["Fac"], bp.inputs["Height"])

    add_ao_weather(
        nt, N, L, mul.outputs[2], p,
        ao_dist=ao_dist,
        ao_amt=ao_amt,
        edge_wear=edge_wear,
        rough_val=rough,
        shader_bevel=shader_bevel,
        normal_in=bp.outputs["Normal"],
    )
    p.inputs["Metallic"].default_value = metal
    p.inputs["Coat Weight"].default_value = coat
    p.inputs["Coat Roughness"].default_value = coat_rough
    if em is not None:
        p.inputs["Emission Color"].default_value = (*em, 1.0)
        p.inputs["Emission Strength"].default_value = ems
    return m


# ====================================================================== bmesh Primitives
def _tag_faces(faces: Iterable[bmesh.types.BMFace], mi: int, smooth: bool | None = None) -> None:
    for f in faces:
        f.material_index = mi
        if smooth is not None:
            f.smooth = smooth


def obj_from_bm(
    name: str,
    bm: bmesh.types.BMesh,
    mats,
    *,
    bevel: float = 0.0,
    seg: int = 2,
    smooth: bool = False,
    parent=None,
    col=None,
):
    """Finalize a BMesh into a Blender mesh object linked to the active collection."""
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for mt in mats if isinstance(mats, (list, tuple)) else [mats]:
        me.materials.append(mt)
    if smooth:
        for pl in me.polygons:
            pl.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    target_col = col or get_collection()
    target_col.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    if bevel > 0.0:
        bv = obj.modifiers.new("Bevel", "BEVEL")
        bv.width = bevel
        bv.segments = seg
        bv.limit_method = "ANGLE"
        bv.angle_limit = math.radians(35.0)
        bv.harden_normals = False
    return obj


def box(bm, center: Sequence[float], size: Sequence[float], *, rot: float = 0.0, mi: int = 0, taper: float = 0.0):
    """Create a box anchored at bottom-center ``center=(x, y, z0)`` with dimensions ``(sx, sy, sz)``."""
    res = bmesh.ops.create_cube(bm, size=1.0)
    vs = res["verts"]
    if taper:
        for v in vs:
            if v.co.z > 0.0:
                v.co.x *= (1.0 - taper)
                v.co.y *= (1.0 - taper)
    mat = (
        Matrix.Translation((center[0], center[1], center[2] + size[2] * 0.5))
        @ Matrix.Rotation(rot, 4, "Z")
        @ Matrix.Diagonal((size[0], size[1], size[2], 1.0))
    )
    bmesh.ops.transform(bm, matrix=mat, verts=vs)
    faces = list({f for v in vs for f in v.link_faces})
    _tag_faces(faces, mi)
    return vs, faces


def cyl(
    bm,
    center: Sequence[float],
    r1: float,
    h: float,
    *,
    seg: int = 20,
    r2: float | None = None,
    mi: int = 0,
    axis: str = "Z",
    rot=None,
    smooth: bool = True,
):
    """Create a capped cylinder/frustum anchored at base ``center`` along Z/X/Y."""
    res = bmesh.ops.create_cone(
        bm, cap_ends=True, segments=seg, radius1=r1, radius2=r1 if r2 is None else r2, depth=h
    )
    vs = res["verts"]
    bmesh.ops.translate(bm, vec=(0.0, 0.0, h * 0.5), verts=vs)
    if axis == "X":
        bmesh.ops.rotate(bm, verts=vs, matrix=Matrix.Rotation(math.pi / 2.0, 3, "Y"))
    elif axis == "Y":
        bmesh.ops.rotate(bm, verts=vs, matrix=Matrix.Rotation(-math.pi / 2.0, 3, "X"))
    if rot is not None:
        bmesh.ops.rotate(bm, verts=vs, matrix=rot)
    bmesh.ops.translate(bm, vec=center, verts=vs)
    faces = list({f for v in vs for f in v.link_faces})
    _tag_faces(faces, mi, smooth=smooth)
    return vs


def sphere(bm, center: Sequence[float], r: float, *, mi: int = 0, seg: int = 12, sz: float = 1.0, smooth: bool = True):
    res = bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=max(6, seg // 2), radius=r)
    vs = res["verts"]
    if sz != 1.0:
        for v in vs:
            v.co.z *= sz
    bmesh.ops.translate(bm, vec=center, verts=vs)
    faces = list({f for v in vs for f in v.link_faces})
    _tag_faces(faces, mi, smooth=smooth)
    return vs


def lathe(bm, profile_rz: Sequence[tuple[float, float]], *, seg: int = 32, mi: int = 0, center=(0, 0, 0), smooth: bool = True):
    """Revolve an open ``[(r, z), ...]`` profile around Z and cap top/bottom."""
    rings = []
    cx, cy, cz = center
    for r, z in profile_rz:
        ring = [
            bm.verts.new((cx + r * math.cos(2.0 * math.pi * k / seg), cy + r * math.sin(2.0 * math.pi * k / seg), cz + z))
            for k in range(seg)
        ]
        rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        for k in range(seg):
            kn = (k + 1) % seg
            f = bm.faces.new((a[k], a[kn], b[kn], b[k]))
            f.material_index = mi
            f.smooth = smooth
    for ring, rev in ((rings[0], True), (rings[-1], False)):
        f = bm.faces.new(list(reversed(ring)) if rev else ring)
        f.material_index = mi
        f.smooth = False
    return rings


def lathe_ring_closed(
    bm,
    profile_rz: Sequence[tuple[float, float]],
    *,
    seg: int = 144,
    mi_per_seg: Sequence[int] | None = None,
    smooth: bool = True,
):
    """Revolve a closed cross-section ``[(r0, z0), ...]`` around Z into a watertight ring."""
    n_p = len(profile_rz)
    rings = []
    for r, z in profile_rz:
        ring = []
        for k in range(seg):
            a = 2.0 * math.pi * k / seg
            ring.append(bm.verts.new((r * math.cos(a), r * math.sin(a), z)))
        rings.append(ring)

    faces = []
    for pi in range(n_p):
        ra = rings[pi]
        rb = rings[(pi + 1) % n_p]
        mi = mi_per_seg[pi] if mi_per_seg is not None else 0
        for k in range(seg):
            kn = (k + 1) % seg
            try:
                f = bm.faces.new((ra[k], ra[kn], rb[kn], rb[k]))
                f.material_index = mi
                f.smooth = smooth
                faces.append(f)
            except ValueError:
                pass
    return faces


def arc_strip(bm, r_in: float, r_out: float, z0: float, z1: float, a0: float, a1: float, *, segs: int = 8, mi: int = 0):
    """Create a 3D polar-arc inlay strip with closed endcaps."""
    if segs < 1 or abs(a1 - a0) < 1e-6 or r_out <= r_in + 1e-6:
        return
    cols = []
    for i in range(segs + 1):
        a = a0 + (a1 - a0) * i / segs
        ca, sa = math.cos(a), math.sin(a)
        cols.append(
            (
                bm.verts.new((r_in * ca, r_in * sa, z0)),
                bm.verts.new((r_out * ca, r_out * sa, z0)),
                bm.verts.new((r_out * ca, r_out * sa, z1)),
                bm.verts.new((r_in * ca, r_in * sa, z1)),
            )
        )
    for i in range(segs):
        c0, c1 = cols[i], cols[i + 1]
        for q in (
            (c0[3], c0[2], c1[2], c1[3]),
            (c0[0], c1[0], c1[1], c0[1]),
            (c0[1], c1[1], c1[2], c0[2]),
            (c0[0], c0[3], c1[3], c1[0]),
        ):
            f = bm.faces.new(q)
            f.material_index = mi
    for cap in (
        (cols[0][0], cols[0][1], cols[0][2], cols[0][3]),
        (cols[-1][3], cols[-1][2], cols[-1][1], cols[-1][0]),
    ):
        f = bm.faces.new(cap)
        f.material_index = mi


def radial_bar_polar(bm, r0: float, r1: float, tang_off: float, w_tang: float, z0: float, z1: float, ang: float, *, mi: int = 0):
    """Place a radial inlay bar at polar angle ``ang`` over ``[r0..r1]``."""
    rl = abs(r1 - r0)
    if rl < 1e-5:
        return
    ca, sa = math.cos(ang), math.sin(ang)
    tx, ty = -sa, ca
    rm = (r0 + r1) * 0.5
    box(bm, (rm * ca + tang_off * tx, rm * sa + tang_off * ty, z0), (rl, w_tang, z1 - z0), rot=ang, mi=mi)


def segment_bar(bm, p0: Vector, p1: Vector, width: float, height: float, *, mi: int = 0):
    """Create a rectangular bar spanning arbitrary 3D points ``p0 -> p1``."""
    v0, v1 = Vector(p0), Vector(p1)
    d = v1 - v0
    length = d.length
    if length < 1e-6:
        return
    dn = d / length
    up = Vector((0.0, 0.0, 1.0)) if abs(dn.z) < 0.95 else Vector((1.0, 0.0, 0.0))
    side = dn.cross(up).normalized()
    real_up = side.cross(dn).normalized()
    rot_m = Matrix(
        (
            (dn.x, side.x, real_up.x, 0.0),
            (dn.y, side.y, real_up.y, 0.0),
            (dn.z, side.z, real_up.z, 0.0),
            (0.0, 0.0, 0.0, 1.0),
        )
    )
    res = bmesh.ops.create_cube(bm, size=1.0)
    vs = res["verts"]
    mat = Matrix.Translation((v0 + v1) * 0.5) @ rot_m @ Matrix.Diagonal((length, width, height, 1.0))
    bmesh.ops.transform(bm, matrix=mat, verts=vs)
    _tag_faces({f for v in vs for f in v.link_faces}, mi, smooth=False)


def tube_sweep(bm, points: Sequence, radii, *, seg: int = 12, mi: int = 0, smooth: bool = True, cap: bool = True):
    """Sweep a circular cross-section along a 3D polyline with parallel-transport frames."""
    pts = [Vector(p) for p in points]
    n = len(pts)
    if n < 2:
        return
    r_list = [float(radii)] * n if isinstance(radii, (int, float)) else [float(r) for r in radii]

    tangents = []
    for i in range(n):
        if i == 0:
            t = pts[1] - pts[0]
        elif i == n - 1:
            t = pts[-1] - pts[-2]
        else:
            t = pts[i + 1] - pts[i - 1]
        tangents.append(t.normalized() if t.length > 1e-7 else Vector((1.0, 0.0, 0.0)))

    ref = Vector((0.0, 0.0, 1.0)) if abs(tangents[0].z) < 0.9 else Vector((0.0, 1.0, 0.0))
    nrm = tangents[0].cross(ref).normalized()
    bnm = tangents[0].cross(nrm).normalized()

    rings = []
    for i in range(n):
        if i > 0:
            t_cur = tangents[i]
            nrm = (nrm - t_cur * nrm.dot(t_cur))
            if nrm.length < 1e-6:
                ref = Vector((0.0, 0.0, 1.0)) if abs(t_cur.z) < 0.9 else Vector((0.0, 1.0, 0.0))
                nrm = t_cur.cross(ref)
            nrm.normalize()
            bnm = t_cur.cross(nrm).normalized()
        rad = r_list[i]
        ring = []
        for k in range(seg):
            a = 2.0 * math.pi * k / seg
            co = pts[i] + nrm * (math.cos(a) * rad) + bnm * (math.sin(a) * rad)
            ring.append(bm.verts.new(co))
        rings.append(ring)

    for i in range(n - 1):
        r0, r1 = rings[i], rings[i + 1]
        for k in range(seg):
            kn = (k + 1) % seg
            try:
                f = bm.faces.new((r0[k], r0[kn], r1[kn], r1[k]))
                f.material_index = mi
                f.smooth = smooth
            except ValueError:
                pass
    if cap:
        for ring, rev in ((rings[0], True), (rings[-1], False)):
            try:
                f = bm.faces.new(list(reversed(ring)) if rev else ring)
                f.material_index = mi
                f.smooth = False
            except ValueError:
                pass
