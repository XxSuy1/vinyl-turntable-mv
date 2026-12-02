"""100% procedural 1980s Retro Grand Cinema sculptural turntable & nocturnal harbor veranda.

Zero external textures, zero external fonts, and zero real-person portraits required.
Distilled from a shipped 2K30 Cycles OptiX multi-camera production:
- Chamfered octagonal dark-walnut & emerald-enamel plinth with satin champagne-brass trim
- Open recessed central miniature-stage well (``STAGE_Z = -0.015``, ``STAGE_R = 0.810``)
  ringed by an anisotropic procedural micro-groove vinyl band (``r = 0.838..1.000``)
- Parabolic crimson-and-gold marquee arch with 3-phase beat-chase bulbs & dual neon tubes
- Left 35mm dual-reel cinema projector with independently rigged front/rear spinning reels
  and pure-additive soft Tyndall projection beam
- Right spotlight gimbal tonearm & subtle Art Deco emerald-enamel maker nameplate
- Anti-washout procedural backlit title signbox (``Base Color = 0.008``, ``Specular = 0.02``,
  ``Coat = 0.0``, ``Emission = 0.78``, ``Fresnel * 0.08`` front glass)
- Nocturnal harbor balcony backdrop (arched window, sheer curtains, twinkling city lights,
  brass storm lanterns) with zero portraits or third-party assets.
"""

from __future__ import annotations

import math
from typing import Dict, List, Optional, Tuple

import bmesh
import bpy
from mathutils import Matrix, Vector

# ====================================================================== Canonical Coordinates

Z0 = 0.000
STAGE_Z = -0.015
STAGE_R = 0.810
DECK_Z = -0.055
FLOOR_Z = -0.525
BASE_BOT_Z = -0.472


# ====================================================================== Geometry Helpers

def _set_in(node, name: str, val) -> None:
    if name in node.inputs:
        node.inputs[name].default_value = val


def make_collection(scene, name: str, parent=None):
    col = bpy.data.collections.new(name)
    if parent is None:
        scene.collection.children.link(col)
    else:
        parent.children.link(col)
    return col


def link_mesh(col, name: str, bm, mats, smooth: bool = True, loc=(0, 0, 0), rot=(0, 0, 0)):
    if len(bm.faces) > 1:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = smooth
    for m in mats:
        me.materials.append(m)
    obj = bpy.data.objects.new(name, me)
    obj.location = loc
    obj.rotation_euler = rot
    col.objects.link(obj)
    return obj


def add_box(bm, center, size, mi: int = 0, bevel: float = 0.0, seg: int = 2, mat_xform=None):
    ret = bmesh.ops.create_cube(bm, size=1.0)
    verts = ret["verts"]
    bmesh.ops.scale(bm, vec=size, verts=verts)
    if bevel > 0.0:
        edges = list({e for v in verts for e in v.link_edges})
        res = bmesh.ops.bevel(bm, geom=edges, offset=bevel, segments=seg, affect="EDGES", clamp_overlap=True)
        verts = [v for v in (set(verts) | set(res.get("verts", []))) if v.is_valid]
    if mat_xform is not None:
        bmesh.ops.transform(bm, matrix=mat_xform, verts=verts)
    else:
        bmesh.ops.translate(bm, vec=center, verts=verts)
    for f in {f for v in verts for f in v.link_faces if f.is_valid}:
        f.material_index = mi
    return verts


def add_cyl(bm, center, r1, r2, depth, seg: int = 40, mi: int = 0, bevel: float = 0.0, axis: str = "Z", mat_xform=None):
    ret = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r1, radius2=r2, depth=depth)
    verts = ret["verts"]
    if bevel > 0.0:
        cap_edges = list({e for v in verts for e in v.link_edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-4})
        if cap_edges:
            res = bmesh.ops.bevel(bm, geom=cap_edges, offset=bevel, segments=2, affect="EDGES", clamp_overlap=True)
            verts = [v for v in (set(verts) | set(res.get("verts", []))) if v.is_valid]
    if axis == "X":
        bmesh.ops.rotate(bm, matrix=Matrix.Rotation(math.pi * 0.5, 3, "Y"), verts=verts)
    elif axis == "Y":
        bmesh.ops.rotate(bm, matrix=Matrix.Rotation(math.pi * 0.5, 3, "X"), verts=verts)
    if mat_xform is not None:
        bmesh.ops.transform(bm, matrix=mat_xform, verts=verts)
    else:
        bmesh.ops.translate(bm, vec=center, verts=verts)
    for f in {f for v in verts for f in v.link_faces if f.is_valid}:
        f.material_index = mi
    return verts


def add_ring(bm, center, r_in, r_out, z_bot, z_top, seg: int = 96, mi_top: int = 0, mi_side: int = 0):
    cx, cy = center[0], center[1]
    bi, bo, ti, to = [], [], [], []
    for i in range(seg):
        a = 2.0 * math.pi * i / seg
        ca, sa = math.cos(a), math.sin(a)
        bi.append(bm.verts.new((cx + r_in * ca, cy + r_in * sa, z_bot)))
        bo.append(bm.verts.new((cx + r_out * ca, cy + r_out * sa, z_bot)))
        ti.append(bm.verts.new((cx + r_in * ca, cy + r_in * sa, z_top)))
        to.append(bm.verts.new((cx + r_out * ca, cy + r_out * sa, z_top)))
    for i in range(seg):
        j = (i + 1) % seg
        f_top = bm.faces.new((ti[i], to[i], to[j], ti[j]))
        f_top.material_index = mi_top
        f_bot = bm.faces.new((bi[j], bo[j], bo[i], bi[i]))
        f_bot.material_index = mi_side
        f_out = bm.faces.new((bo[i], bo[j], to[j], to[i]))
        f_out.material_index = mi_side
        f_in = bm.faces.new((bi[j], bi[i], ti[i], ti[j]))
        f_in.material_index = mi_side


def add_prism(bm, poly_2d, z_bot: float, z_top: float, mi_side: int = 0, mi_top: int = 0, mi_bot: int = 0):
    area = sum(
        poly_2d[i][0] * poly_2d[(i + 1) % len(poly_2d)][1] - poly_2d[(i + 1) % len(poly_2d)][0] * poly_2d[i][1]
        for i in range(len(poly_2d))
    )
    pts = list(poly_2d) if area > 0 else list(reversed(poly_2d))
    n = len(pts)
    bv = [bm.verts.new((x, y, z_bot)) for x, y in pts]
    tv = [bm.verts.new((x, y, z_top)) for x, y in pts]
    fb = bm.faces.new(list(reversed(bv)))
    fb.material_index = mi_bot
    ft = bm.faces.new(tv)
    ft.material_index = mi_top
    for i in range(n):
        j = (i + 1) % n
        fs = bm.faces.new((bv[i], bv[j], tv[j], tv[i]))
        fs.material_index = mi_side


def add_tube_along_points(bm, pts: List[Vector], radius: float, seg: int = 12, mi: int = 0, cap: bool = True):
    rings = []
    n = len(pts)
    for i, p in enumerate(pts):
        if i == 0:
            t = (pts[1] - pts[0]).normalized()
        elif i == n - 1:
            t = (pts[-1] - pts[-2]).normalized()
        else:
            t = (pts[i + 1] - pts[i - 1]).normalized()
        up = Vector((0, 0, 1)) if abs(t.z) < 0.92 else Vector((0, 1, 0))
        u = t.cross(up).normalized()
        v = t.cross(u).normalized()
        ring = []
        for k in range(seg):
            a = 2.0 * math.pi * k / seg
            ring.append(bm.verts.new(p + (u * math.cos(a) + v * math.sin(a)) * radius))
        rings.append(ring)
    for i in range(n - 1):
        for k in range(seg):
            kn = (k + 1) % seg
            f = bm.faces.new((rings[i][k], rings[i + 1][k], rings[i + 1][kn], rings[i][kn]))
            f.material_index = mi
    if cap and rings:
        f0 = bm.faces.new(list(reversed(rings[0])))
        f0.material_index = mi
        f1 = bm.faces.new(rings[-1])
        f1.material_index = mi


def chamfered_rect(hx: float, hy: float, c: float) -> List[Tuple[float, float]]:
    return [
        (-hx + c, -hy), (hx - c, -hy), (hx, -hy + c), (hx, hy - c),
        (hx - c, hy), (-hx + c, hy), (-hx, hy - c), (-hx, -hy + c),
    ]


# ====================================================================== Procedural AgX Materials

def make_pbr_mat(
    name: str,
    color: Tuple[float, float, float],
    metallic: float = 0.0,
    roughness: float = 0.35,
    coat: float = 0.0,
    specular: float = 0.5,
    bump_scale: float = 0.0,
    bump_strength: float = 0.0,
    ao_darken: float = 0.18,
):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set_in(bsdf, "Metallic", metallic)
    _set_in(bsdf, "Roughness", roughness)
    _set_in(bsdf, "Coat Weight", coat)
    _set_in(bsdf, "Specular IOR Level", specular)

    if ao_darken > 0.0:
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 8
        ao.inputs["Distance"].default_value = 0.12
        ao.inputs["Color"].default_value = (*color, 1.0)
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "MULTIPLY"
        mix.inputs["Factor"].default_value = ao_darken
        mix.inputs[6].default_value = (*color, 1.0)
        nt.links.new(ao.outputs["Color"], mix.inputs[7])
        nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    else:
        _set_in(bsdf, "Base Color", (*color, 1.0))

    if bump_scale > 0.0 and bump_strength > 0.0:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        ns = nt.nodes.new("ShaderNodeTexNoise")
        ns.inputs["Scale"].default_value = bump_scale
        ns.inputs["Detail"].default_value = 5.0
        bp = nt.nodes.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = bump_strength
        bp.inputs["Distance"].default_value = 0.004
        nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
        nt.links.new(ns.outputs["Fac"], bp.inputs["Height"])
        nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m


def make_emissive_mat(name: str, color: Tuple[float, float, float], strength: float = 3.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.name = "Emission"
    em.inputs["Color"].default_value = (*color, 1.0)
    em.inputs["Strength"].default_value = strength
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return m


def make_vinyl_groove_mat(name: str = "CM_Vinyl_Aniso"):
    """100% procedural physical anisotropic micro-groove vinyl shader."""
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set_in(bsdf, "Base Color", (0.014, 0.014, 0.016, 1.0))
    _set_in(bsdf, "Metallic", 0.05)
    _set_in(bsdf, "Roughness", 0.22)
    _set_in(bsdf, "Anisotropic", 0.86)
    _set_in(bsdf, "Anisotropic Rotation", 0.25)
    _set_in(bsdf, "Coat Weight", 0.35)
    _set_in(bsdf, "Coat Roughness", 0.14)

    tan = nt.nodes.new("ShaderNodeTangent")
    tan.direction_type = "RADIAL"
    tan.axis = "Z"
    nt.links.new(tan.outputs["Tangent"], bsdf.inputs["Tangent"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    vlen = nt.nodes.new("ShaderNodeVectorMath")
    vlen.operation = "LENGTH"
    nt.links.new(tc.outputs["Object"], vlen.inputs[0])

    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "RINGS"
    wave.rings_direction = "Z"
    wave.inputs["Scale"].default_value = 95.0
    wave.inputs["Distortion"].default_value = 0.0
    nt.links.new(tc.outputs["Object"], wave.inputs["Vector"])

    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = 0.26
    bp.inputs["Distance"].default_value = 0.0015
    nt.links.new(wave.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m


def make_anti_washout_signbox_mat(name: str = "CM_Signbox_Backlit"):
    """Anti-washout procedural Art Deco backlit marquee plaque (AgX + Fog Glow safe)."""
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    # Strict anti-washout parameters verified under Cycles AgX + Fog Glow
    _set_in(bsdf, "Base Color", (0.008, 0.008, 0.008, 1.0))
    _set_in(bsdf, "Roughness", 0.72)
    _set_in(bsdf, "Specular IOR Level", 0.02)
    _set_in(bsdf, "Coat Weight", 0.0)
    _set_in(bsdf, "Emission Strength", 0.78)

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    # Warm cream parchment backdrop with subtle Art Deco horizontal trim & radial vignette
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.46, 0.28, 0.14, 1.0)
    e1 = ramp.color_ramp.elements.new(0.14)
    e1.color = (0.82, 0.68, 0.48, 1.0)
    e2 = ramp.color_ramp.elements.new(0.86)
    e2.color = (0.82, 0.68, 0.48, 1.0)
    ramp.color_ramp.elements[1].position = 1.0
    ramp.color_ramp.elements[1].color = (0.46, 0.28, 0.14, 1.0)
    nt.links.new(sep.outputs["Y"], ramp.inputs["Fac"])

    gamma = nt.nodes.new("ShaderNodeGamma")
    gamma.inputs["Gamma"].default_value = 1.60
    nt.links.new(ramp.outputs["Color"], gamma.inputs["Color"])
    nt.links.new(gamma.outputs["Color"], bsdf.inputs["Emission Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m


def make_fresnel_glass_mat(name: str = "CM_Signbox_Glass", fresnel_scale: float = 0.08):
    """Low-glare protective front glass (Fresnel * 0.08) preventing glare washout."""
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    gl = nt.nodes.new("ShaderNodeBsdfGlossy")
    gl.inputs["Color"].default_value = (0.95, 0.92, 0.88, 1.0)
    gl.inputs["Roughness"].default_value = 0.06
    fr = nt.nodes.new("ShaderNodeFresnel")
    fr.inputs["IOR"].default_value = 1.48
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = fresnel_scale
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(fr.outputs["Fac"], mul.inputs[0])
    nt.links.new(mul.outputs["Value"], mix.inputs["Fac"])
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(gl.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    return m


def make_tyndall_beam_mat(name: str = "CM_Tyndall_Beam", color=(1.0, 0.82, 0.52), strength: float = 0.24):
    """Pure-additive soft volumetric projection cone (zero hard shadows or occlusion)."""
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    add = nt.nodes.new("ShaderNodeAddShader")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    em = nt.nodes.new("ShaderNodeEmission")
    em.name = "Emission"
    em.inputs["Color"].default_value = (*color, 1.0)

    lp = nt.nodes.new("ShaderNodeLightPath")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.35
    inv = nt.nodes.new("ShaderNodeMath")
    inv.operation = "SUBTRACT"
    inv.inputs[0].default_value = 1.0
    nt.links.new(lw.outputs["Facing"], inv.inputs[1])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    fade = nt.nodes.new("ShaderNodeMath")
    fade.operation = "MULTIPLY"
    nt.links.new(inv.outputs["Value"], fade.inputs[0])
    nt.links.new(sep.outputs["Z"], fade.inputs[1])

    cam_gate = nt.nodes.new("ShaderNodeMath")
    cam_gate.operation = "MULTIPLY"
    nt.links.new(fade.outputs["Value"], cam_gate.inputs[0])
    nt.links.new(lp.outputs["Is Camera Ray"], cam_gate.inputs[1])

    val = nt.nodes.new("ShaderNodeValue")
    val.name = "BeamStrength"
    val.outputs[0].default_value = strength
    sc = nt.nodes.new("ShaderNodeMath")
    sc.operation = "MULTIPLY"
    nt.links.new(cam_gate.outputs["Value"], sc.inputs[0])
    nt.links.new(val.outputs[0], sc.inputs[1])
    nt.links.new(sc.outputs["Value"], em.inputs["Strength"])

    nt.links.new(tr.outputs[0], add.inputs[0])
    nt.links.new(em.outputs[0], add.inputs[1])
    nt.links.new(add.outputs[0], out.inputs["Surface"])
    return m


# ====================================================================== Cycles & Compositor Setup

def setup_cinema_cycles(scene, samples: int = 48, res_x: int = 1920, res_y: int = 1080) -> None:
    scene.render.engine = "CYCLES"
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    scene.render.use_persistent_data = True
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.40

    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.025
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    scene.cycles.transparent_max_bounces = 24
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 6

    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    scene.view_settings.exposure = -0.48

    # Try GPU acceleration gracefully (OPTIX -> CUDA -> CPU fallback)
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for dev_type in ("OPTIX", "CUDA", "HIP", "METAL"):
            try:
                prefs.compute_device_type = dev_type
                prefs.get_devices()
                devs = [d for d in prefs.devices if d.type == dev_type]
                if devs:
                    for d in prefs.devices:
                        d.use = d.type == dev_type
                    scene.cycles.device = "GPU"
                    scene.cycles.denoising_use_gpu = True
                    break
            except Exception:
                continue
    except Exception:
        pass


def setup_fog_glow_compositor(scene, threshold: float = 2.1, strength: float = 0.26) -> None:
    """Attach restrained AgX Fog Glow glare (Blender 5.x/4.x compatible)."""
    if hasattr(scene, "use_nodes"):
        scene.use_nodes = True
    nt = getattr(scene, "node_tree", None)
    if nt is None and hasattr(scene, "compositing_node_group"):
        if scene.compositing_node_group is None:
            scene.compositing_node_group = bpy.data.node_groups.new("Cinema_Compositor", "CompositorNodeTree")
        nt = scene.compositing_node_group
    if nt is None:
        return
    nt.nodes.clear()
    if hasattr(nt, "interface") and not any(s.in_out == "OUTPUT" for s in nt.interface.items_tree):
        nt.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")

    rl = nt.nodes.new("CompositorNodeRLayers")
    glare = nt.nodes.new("CompositorNodeGlare")
    if hasattr(glare, "glare_type"):
        glare.glare_type = "FOG_GLOW"
    elif "Type" in glare.inputs:
        for opt in ("Fog Glow", "Bloom", "FOG_GLOW"):
            try:
                glare.inputs["Type"].default_value = opt
                break
            except Exception:
                pass
    if hasattr(glare, "quality"):
        glare.quality = "HIGH"
    elif "Quality" in glare.inputs:
        for opt in ("High", "HIGH", "Medium"):
            try:
                glare.inputs["Quality"].default_value = opt
                break
            except Exception:
                pass
    for sock_name, val in (("Threshold", threshold), ("Size", 0.68), ("Strength", strength), ("Mix", -0.35)):
        if sock_name in glare.inputs:
            try:
                glare.inputs[sock_name].default_value = val
            except Exception:
                pass
    if hasattr(glare, "threshold"):
        glare.threshold = threshold
    if hasattr(glare, "mix"):
        glare.mix = -1.0 + 2.0 * min(0.5, max(0.0, strength))

    comp = None
    for cls_name in ("NodeGroupOutput", "CompositorNodeComposite"):
        try:
            comp = nt.nodes.new(cls_name)
            break
        except Exception:
            continue
    if comp is None:
        return
    nt.links.new(rl.outputs["Image"], glare.inputs["Image"])
    nt.links.new(glare.outputs["Image"], comp.inputs[0])


# ====================================================================== Main Builder

def _add_text_mesh(col, name: str, text: str, size: float, depth: float, mat, loc, rot):
    curve = bpy.data.curves.new(name + "_Curve", type="FONT")
    curve.body = text
    curve.size = size
    curve.extrude = depth * 0.5
    curve.bevel_depth = min(0.0025, depth * 0.15)
    curve.align_x = "CENTER"
    curve.align_y = "CENTER"
    obj = bpy.data.objects.new(name, curve)
    obj.location = loc
    obj.rotation_euler = rot
    obj.data.materials.append(mat)
    col.objects.link(obj)
    return obj


def build_cinema_turntable(
    scene,
    *,
    title: str = "MIDNIGHT JAZZ",
    watermark: str = "STUDIO",
    include_backdrop: bool = True,
) -> Dict:
    """Build the full procedural 1980s Grand Cinema turntable & nocturnal veranda backdrop.

    Returns a dictionary of rigged pivots, emissive materials, and lights ready for animation.
    """
    col = make_collection(scene, "Cinema_Turntable")

    # Shared calibrated AgX materials
    m_walnut = make_pbr_mat("CM_Walnut_Lacquer", (0.030, 0.018, 0.012), metallic=0.0, roughness=0.24, coat=0.45, bump_scale=28.0, bump_strength=0.05)
    m_emerald = make_pbr_mat("CM_Emerald_Enamel", (0.016, 0.135, 0.105), metallic=0.10, roughness=0.22, coat=0.55)
    m_crimson = make_pbr_mat("CM_Crimson_Lacquer", (0.380, 0.022, 0.026), metallic=0.08, roughness=0.24, coat=0.52)
    m_velvet = make_pbr_mat("CM_Crimson_Velvet", (0.280, 0.016, 0.020), metallic=0.0, roughness=0.82, coat=0.0, bump_scale=65.0, bump_strength=0.08)
    m_brass = make_pbr_mat("CM_Satin_Brass", (0.82, 0.62, 0.28), metallic=0.94, roughness=0.23, coat=0.12)
    m_chrome = make_pbr_mat("CM_Polished_Chrome", (0.86, 0.87, 0.90), metallic=0.98, roughness=0.12)
    m_dark_metal = make_pbr_mat("CM_Projector_Gunmetal", (0.045, 0.048, 0.054), metallic=0.82, roughness=0.32)
    m_well = make_pbr_mat("CM_Stage_Well_Black", (0.012, 0.012, 0.014), metallic=0.05, roughness=0.30, coat=0.20)
    m_vinyl = make_vinyl_groove_mat("CM_Vinyl_Aniso")
    m_signbox = make_anti_washout_signbox_mat("CM_Signbox_Backlit")
    m_glass = make_fresnel_glass_mat("CM_Signbox_Glass", fresnel_scale=0.08)
    m_dark_ink = make_pbr_mat("CM_Signbox_Ink", (0.06, 0.02, 0.02), metallic=0.1, roughness=0.45)

    # Beat-reactive emissive materials (exposed in return dict)
    m_bulb_0 = make_emissive_mat("CM_Marquee_Bulb_P0", (1.00, 0.84, 0.52), strength=5.5)
    m_bulb_1 = make_emissive_mat("CM_Marquee_Bulb_P1", (1.00, 0.78, 0.44), strength=4.2)
    m_bulb_2 = make_emissive_mat("CM_Marquee_Bulb_P2", (1.00, 0.88, 0.60), strength=3.4)
    m_neon_red = make_emissive_mat("CM_Neon_Crimson", (1.00, 0.16, 0.12), strength=4.2)
    m_neon_teal = make_emissive_mat("CM_Neon_Cyan", (0.28, 0.92, 0.88), strength=3.2)
    m_strobe = make_emissive_mat("CM_Strobe_Warm", (1.00, 0.76, 0.36), strength=2.6)
    m_beam = make_tyndall_beam_mat("CM_Tyndall_Beam", (1.00, 0.84, 0.56), strength=0.22)
    m_lamp_glow = make_emissive_mat("CM_Lantern_Glow", (1.00, 0.68, 0.28), strength=6.5)

    # 1. Octagonal Grand Cinema Plinth + Emerald Skirt + Brass Feet (z = FLOOR_Z..-0.055)
    bm = bmesh.new()
    # Lower stepped skirt
    add_prism(bm, chamfered_rect(1.56, 1.30, 0.34), BASE_BOT_Z, -0.340, mi_side=1, mi_top=4, mi_bot=0)
    # Main crimson lacquer body band
    add_prism(bm, chamfered_rect(1.50, 1.24, 0.31), -0.340, -0.105, mi_side=2, mi_top=4, mi_bot=0)
    # Upper walnut chamfered deck with satin brass rim
    add_prism(bm, chamfered_rect(1.54, 1.28, 0.33), -0.105, DECK_Z, mi_side=4, mi_top=0, mi_bot=4)
    # Recessed well bottom floor (STAGE_Z = -0.015) + emerald collar (kept cleanly below well floor)
    add_cyl(bm, (0.0, 0.0, (DECK_Z + STAGE_Z) * 0.5 - 0.008), 1.11, 1.09, STAGE_Z - DECK_Z - 0.004, seg=96, mi=1)
    add_cyl(bm, (0.0, 0.0, STAGE_Z - 0.006), STAGE_R + 0.014, STAGE_R + 0.014, 0.012, seg=96, mi=6)
    # 6 Art Deco brass feet landing cleanly on FLOOR_Z = -0.525
    foot_h = BASE_BOT_Z - FLOOR_Z
    for fx, fy in ((-1.18, -0.88), (0.0, -0.96), (1.18, -0.88), (-1.18, 0.88), (0.0, 0.96), (1.18, 0.88)):
        add_cyl(bm, (fx, fy, FLOOR_Z + foot_h * 0.5), 0.072, 0.095, foot_h, seg=24, mi=4)
    link_mesh(
        col,
        "CM_Plinth_Body",
        bm,
        [m_walnut, m_emerald, m_crimson, m_velvet, m_brass, m_chrome, m_well],
        smooth=False,
    )

    # 2. Hollow Anisotropic Vinyl Ring (r = 0.838..1.000, z = 0.000) + Brass Inner Lip + 72 Strobe Rim
    bm_v = bmesh.new()
    add_ring(bm_v, (0.0, 0.0), 0.812, 0.838, STAGE_Z, 0.004, seg=96, mi_top=1, mi_side=1)
    add_ring(bm_v, (0.0, 0.0), 0.838, 1.000, -0.020, Z0, seg=128, mi_top=0, mi_side=1)
    add_ring(bm_v, (0.0, 0.0), 1.000, 1.058, -0.038, -0.006, seg=96, mi_top=1, mi_side=1)
    for i in range(72):
        a = 2.0 * math.pi * i / 72.0
        r_dot = 1.028
        add_cyl(bm_v, (r_dot * math.cos(a), r_dot * math.sin(a), -0.004), 0.009, 0.009, 0.008, seg=10, mi=2)
    vinyl_ring_obj = link_mesh(col, "CM_Vinyl_Platter_Ring", bm_v, [m_vinyl, m_brass, m_strobe], smooth=True)

    # 3. Parabolic Grand Cinema Marquee Arch + Velvet Balustrade + Dual Neon + 3-Phase Marquee Bulbs
    bm_arch = bmesh.new()
    arch_y = 0.58
    arch_pts_outer: List[Vector] = []
    arch_pts_inner: List[Vector] = []
    arch_pts_mid: List[Vector] = []
    n_arch = 36
    for i in range(n_arch + 1):
        u = -1.0 + 2.0 * i / n_arch
        x = u * 1.24
        z_outer = DECK_Z + 1.14 * (1.0 - 0.84 * u * u)
        z_inner = DECK_Z + 1.01 * (1.0 - 0.84 * u * u)
        z_mid = 0.5 * (z_outer + z_inner)
        arch_pts_outer.append(Vector((x, arch_y, z_outer)))
        arch_pts_inner.append(Vector((x, arch_y, z_inner)))
        arch_pts_mid.append(Vector((x, arch_y - 0.045, z_mid)))

    add_tube_along_points(bm_arch, arch_pts_outer, 0.056, seg=14, mi=0)  # Crimson arch rib
    add_tube_along_points(bm_arch, [p + Vector((0, -0.032, 0.025)) for p in arch_pts_outer], 0.015, seg=10, mi=3)  # Red neon
    add_tube_along_points(bm_arch, [p + Vector((0, -0.028, -0.022)) for p in arch_pts_inner], 0.013, seg=10, mi=4)  # Cyan neon
    add_tube_along_points(bm_arch, arch_pts_inner, 0.032, seg=12, mi=1)  # Brass inner trim

    # 27 Marquee Bulbs grouped into 3 chase phases
    for bi in range(27):
        u = -0.92 + 1.84 * bi / 26.0
        x = u * 1.24
        z = DECK_Z + 1.075 * (1.0 - 0.84 * u * u)
        mi_b = 5 + (bi % 3)
        ret = bmesh.ops.create_uvsphere(bm_arch, u_segments=12, v_segments=8, radius=0.020)
        bmesh.ops.translate(bm_arch, vec=(x, arch_y - 0.052, z), verts=ret["verts"])
        for f in {f for v in ret["verts"] for f in v.link_faces}:
            f.material_index = mi_b

    # Rear curved crimson velvet cinema railing + gold handrail
    rail_pts: List[Vector] = []
    for i in range(25):
        a = math.radians(15.0 + 150.0 * i / 24.0)
        rx, ry = 1.10 * math.cos(a), 1.10 * math.sin(a)
        rail_pts.append(Vector((rx, ry, 0.34)))
        if i % 1 == 0:
            add_box(bm_arch, (rx, ry, 0.14), (0.055, 0.028, 0.36), mi=2, bevel=0.005)
    add_tube_along_points(bm_arch, rail_pts, 0.022, seg=12, mi=1)

    # Twin Art Deco side lantern pylons flanking the arch
    for sx in (-1.22, 1.22):
        add_cyl(bm_arch, (sx, arch_y, 0.16), 0.115, 0.105, 0.44, seg=20, mi=0)
        add_cyl(bm_arch, (sx, arch_y, 0.40), 0.128, 0.128, 0.045, seg=20, mi=1)
        add_cyl(bm_arch, (sx, arch_y, 0.47), 0.068, 0.068, 0.10, seg=16, mi=5)
        add_cyl(bm_arch, (sx, arch_y, 0.54), 0.095, 0.032, 0.055, seg=16, mi=1)

    link_mesh(
        col,
        "CM_Marquee_Arch",
        bm_arch,
        [m_crimson, m_brass, m_velvet, m_neon_red, m_neon_teal, m_bulb_0, m_bulb_1, m_bulb_2],
        smooth=True,
    )

    # 4. Left 35mm Dual-Reel Cinema Projector (Rigged Reels + Soft Additive Tyndall Beam)
    proj_root = bpy.data.objects.new("CM_Projector_Root", None)
    proj_root.location = (-1.18, -0.14, DECK_Z)
    proj_root.rotation_euler = (0.0, 0.0, math.radians(-26.0))
    col.objects.link(proj_root)

    bm_pb = bmesh.new()
    add_box(bm_pb, (0.0, 0.0, 0.12), (0.28, 0.22, 0.24), mi=0, bevel=0.012)
    add_box(bm_pb, (0.0, 0.0, 0.02), (0.34, 0.28, 0.04), mi=1, bevel=0.006)
    add_cyl(bm_pb, (0.19, 0.0, 0.15), 0.065, 0.052, 0.15, seg=28, mi=2, axis="X")
    add_cyl(bm_pb, (0.26, 0.0, 0.15), 0.048, 0.048, 0.02, seg=24, mi=3, axis="X")
    proj_body = link_mesh(col, "CM_Projector_Body", bm_pb, [m_dark_metal, m_emerald, m_brass, m_bulb_0], smooth=True)
    proj_body.parent = proj_root

    def _make_reel(rname: str, loc):
        piv = bpy.data.objects.new(rname, None)
        piv.location = loc
        piv.parent = proj_root
        col.objects.link(piv)
        bm_r = bmesh.new()
        add_ring(bm_r, (0.0, 0.0), 0.125, 0.165, -0.022, 0.022, seg=36, mi_top=0, mi_side=0)
        add_cyl(bm_r, (0.0, 0.0, 0.0), 0.038, 0.038, 0.052, seg=20, mi=1)
        for k in range(5):
            a = 2.0 * math.pi * k / 5.0
            xf = Matrix.Translation((0.08 * math.cos(a), 0.08 * math.sin(a), 0.0)) @ Matrix.Rotation(a, 4, "Z")
            add_box(bm_r, (0, 0, 0), (0.11, 0.022, 0.018), mi=0, mat_xform=xf)
        bmesh.ops.rotate(bm_r, matrix=Matrix.Rotation(math.pi * 0.5, 3, "X"), verts=bm_r.verts)
        ro = link_mesh(col, rname + "_Mesh", bm_r, [m_chrome, m_brass], smooth=True)
        ro.parent = piv
        return piv

    reel_front = _make_reel("Proj_Reel_Front_Pivot", (0.06, -0.05, 0.42))
    reel_rear = _make_reel("Proj_Reel_Rear_Pivot", (-0.16, 0.06, 0.36))

    # Soft additive Tyndall projector cone
    bm_cone = bmesh.new()
    ret_c = bmesh.ops.create_cone(bm_cone, cap_ends=False, segments=32, radius1=0.042, radius2=0.38, depth=1.35)
    bmesh.ops.rotate(bm_cone, matrix=Matrix.Rotation(math.pi * 0.5, 3, "Y"), verts=ret_c["verts"])
    bmesh.ops.translate(bm_cone, vec=(0.94, 0.0, 0.15), verts=ret_c["verts"])
    beam_obj = link_mesh(col, "CM_Projector_TyndallBeam", bm_cone, [m_beam], smooth=True)
    beam_obj.parent = proj_root
    beam_obj.visible_shadow = False

    # 5. Right Spotlight Gimbal Tonearm
    arm_base = bpy.data.objects.new("CM_Tonearm_Base", None)
    arm_base.location = (1.16, 0.04, DECK_Z)
    col.objects.link(arm_base)

    bm_ab = bmesh.new()
    add_box(bm_ab, (0.0, 0.0, 0.045), (0.34, 0.34, 0.09), mi=0, bevel=0.010)
    add_cyl(bm_ab, (0.0, 0.0, 0.14), 0.095, 0.080, 0.12, seg=28, mi=1)
    ab_mesh = link_mesh(col, "CM_Tonearm_Pedestal", bm_ab, [m_emerald, m_brass], smooth=True)
    ab_mesh.parent = arm_base

    arm_yaw = bpy.data.objects.new("Cinema_Arm_Yaw", None)
    arm_yaw.location = (0.0, 0.0, 0.21)
    arm_yaw.parent = arm_base
    col.objects.link(arm_yaw)

    arm_lift = bpy.data.objects.new("Cinema_Arm_Lift", None)
    arm_lift.parent = arm_yaw
    col.objects.link(arm_lift)

    bm_ta = bmesh.new()
    add_cyl(bm_ta, (0.0, 0.0, 0.0), 0.055, 0.055, 0.08, seg=20, mi=0)
    add_cyl(bm_ta, (0.0, 0.14, 0.0), 0.042, 0.042, 0.075, seg=20, mi=1, axis="Y")
    # Curved brass arm sweeping forward onto the vinyl groove ring
    ta_pts = [Vector((0.0, 0.10, 0.0)), Vector((0.0, -0.32, 0.01)), Vector((-0.14, -0.62, -0.03)), Vector((-0.24, -0.78, -0.09))]
    add_tube_along_points(bm_ta, ta_pts, 0.016, seg=14, mi=0)
    # Spotlight headshell & stylus
    add_cyl(bm_ta, (-0.26, -0.82, -0.105), 0.038, 0.028, 0.095, seg=18, mi=0, axis="Y")
    add_cyl(bm_ta, (-0.26, -0.87, -0.105), 0.025, 0.025, 0.012, seg=16, mi=2, axis="Y")
    ta_mesh = link_mesh(col, "CM_Tonearm_Tube", bm_ta, [m_brass, m_dark_metal, m_neon_teal], smooth=True)
    ta_mesh.parent = arm_lift

    # 6. Front Anti-Washout Backlit Signbox + Subtle Integrated Maker Nameplate (ZERO Portraits!)
    bm_sb = bmesh.new()
    # Brass signbox housing
    add_box(bm_sb, (0.0, -1.30, -0.255), (0.98, 0.09, 0.30), mi=0, bevel=0.008)
    # Recessed anti-washout glowing face
    add_box(bm_sb, (0.0, -1.346, -0.255), (0.91, 0.008, 0.235), mi=1)
    # Protective low-glare Fresnel front glass
    add_box(bm_sb, (0.0, -1.354, -0.255), (0.92, 0.004, 0.242), mi=2)
    # Subtle emerald-enamel & brass maker nameplate centered on the upper front lip
    add_box(bm_sb, (0.0, -1.24, -0.045), (0.34, 0.055, 0.062), mi=0, bevel=0.006)
    add_box(bm_sb, (0.0, -1.268, -0.045), (0.305, 0.008, 0.044), mi=3)
    link_mesh(col, "CM_Front_Signbox", bm_sb, [m_brass, m_signbox, m_glass, m_emerald], smooth=False)

    _add_text_mesh(col, "CM_Signbox_TitleText", title[:22], 0.082, 0.008, m_dark_ink, (0.0, -1.351, -0.255), (math.pi * 0.5, 0.0, 0.0))
    _add_text_mesh(col, "CM_Maker_NameplateText", watermark[:14], 0.028, 0.006, m_brass, (0.0, -1.276, -0.044), (math.pi * 0.5, 0.0, 0.0))

    # 7. Nocturnal Harbor Balcony Backdrop (100% Procedural, ZERO Real Portraits!)
    lantern_lights: List = []
    if include_backdrop:
        col_bg = make_collection(scene, "Cinema_Backdrop")
        m_table = make_pbr_mat("CM_Mosaic_Table", (0.015, 0.052, 0.048), metallic=0.04, roughness=0.38, coat=0.22, bump_scale=42.0, bump_strength=0.04)
        m_wall = make_pbr_mat("CM_Veranda_Wall", (0.014, 0.022, 0.024), metallic=0.0, roughness=0.68)
        m_curtain = make_pbr_mat("CM_Sheer_Curtain", (0.28, 0.26, 0.22), metallic=0.0, roughness=0.88)
        m_sky_win = make_emissive_mat("CM_Harbor_WindowLight", (1.0, 0.72, 0.34), strength=3.4)
        m_sky_cyan = make_emissive_mat("CM_Harbor_NeonLight", (0.22, 0.80, 0.92), strength=2.6)

        bm_bg = bmesh.new()
        # Mosaic tabletop landing flush with FLOOR_Z = -0.525
        add_box(bm_bg, (0.0, -0.2, FLOOR_Z - 0.04), (9.5, 6.2, 0.08), mi=0)
        # Left & right veranda window columns + fluted curtains
        for sx in (-2.45, 2.45):
            add_box(bm_bg, (sx, 2.2, 0.95), (0.48, 0.32, 3.6), mi=1)
            for ci in range(4):
                cx = sx - (0.34 if sx > 0 else -0.34) + (ci - 1.5) * 0.095
                add_cyl(bm_bg, (cx, 2.02, 0.95), 0.065, 0.072, 3.4, seg=14, mi=2)
        # Distant nocturnal harbor skyline silhouettes + glowing window points
        skyline_specs = [
            (-2.1, 4.6, 0.48, 1.55), (-1.45, 4.9, 0.42, 2.05), (-0.82, 4.7, 0.52, 1.75),
            (-0.15, 5.1, 0.58, 2.35), (0.55, 4.8, 0.46, 1.90), (1.22, 4.95, 0.54, 2.15),
            (1.92, 4.65, 0.48, 1.65),
        ]
        for bx, by, bw, bh in skyline_specs:
            add_box(bm_bg, (bx, by, FLOOR_Z + bh * 0.5), (bw, 0.24, bh), mi=1)
            rows = int(bh * 4)
            for r in range(1, rows):
                for c in range(3):
                    if (r * 7 + c * 13 + int(bx * 10)) % 3 == 0:
                        wx = bx + (c - 1) * (bw * 0.28)
                        wz = FLOOR_Z + 0.25 + r * 0.21
                        mi_w = 3 if (r + c) % 4 != 0 else 4
                        add_box(bm_bg, (wx, by - 0.13, wz), (0.048, 0.015, 0.032), mi=mi_w)

        # Twin warm brass veranda storm lanterns (left & right table corners)
        for lx, ly in ((-2.05, -0.35), (2.05, -0.35)):
            add_cyl(bm_bg, (lx, ly, FLOOR_Z + 0.04), 0.11, 0.095, 0.08, seg=20, mi=5)
            add_cyl(bm_bg, (lx, ly, FLOOR_Z + 0.16), 0.062, 0.062, 0.15, seg=16, mi=6)
            add_cyl(bm_bg, (lx, ly, FLOOR_Z + 0.26), 0.105, 0.045, 0.05, seg=20, mi=5)
            ld = bpy.data.lights.new(f"CM_StormLantern_{'L' if lx < 0 else 'R'}", type="POINT")
            ld.energy = 14.0
            ld.color = (1.0, 0.66, 0.30)
            ld.shadow_soft_size = 0.10
            lo = bpy.data.objects.new(ld.name, ld)
            lo.location = (lx, ly, FLOOR_Z + 0.18)
            col_bg.objects.link(lo)
            lantern_lights.append(lo)

        link_mesh(
            col_bg,
            "CM_Veranda_Backdrop",
            bm_bg,
            [m_table, m_wall, m_curtain, m_sky_win, m_sky_cyan, m_brass, m_lamp_glow],
            smooth=False,
        )

    # 8. World & 3-Point Cinema Lighting Rig (Constant Front Signbox Fill + Beat-Reactive Key/Rims)
    world = bpy.data.worlds.get("Cinema_World") or bpy.data.worlds.new("Cinema_World")
    scene.world = world
    world.use_nodes = True
    wnt = world.node_tree
    wnt.nodes.clear()
    wout = wnt.nodes.new("ShaderNodeOutputWorld")
    wbg = wnt.nodes.new("ShaderNodeBackground")
    wbg.inputs["Color"].default_value = (0.008, 0.014, 0.024, 1.0)
    wbg.inputs["Strength"].default_value = 0.55
    wnt.links.new(wbg.outputs["Background"], wout.inputs["Surface"])

    def _add_area(lname: str, loc, tgt, energy: float, color, size: float):
        ld = bpy.data.lights.new(lname, type="AREA")
        ld.energy = energy
        ld.color = color
        ld.size = size
        lo = bpy.data.objects.new(lname, ld)
        lo.location = loc
        direction = Vector(tgt) - Vector(loc)
        lo.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        col.objects.link(lo)
        return lo

    key_light = _add_area("CM_Key_Warm", (-2.2, -2.5, 2.8), (0.0, 0.0, 0.12), 145.0, (1.00, 0.84, 0.62), 1.6)
    rim_cool = _add_area("CM_Rim_Cyan", (2.6, 2.2, 2.1), (0.0, 0.0, 0.15), 115.0, (0.48, 0.80, 1.00), 1.8)
    rim_warm = _add_area("CM_Rim_Crimson", (-2.6, 2.1, 1.9), (0.0, 0.0, 0.18), 85.0, (1.00, 0.36, 0.32), 1.5)
    # Constant subtle front fill so the signbox never flickers or washes out
    front_fill = _add_area("CM_Front_Fill_Const", (0.0, -3.4, 0.85), (0.0, -0.4, -0.12), 26.0, (0.92, 0.90, 0.86), 1.2)

    return {
        "collection": col,
        "vinyl_ring": vinyl_ring_obj,
        "reel_front": reel_front,
        "reel_rear": reel_rear,
        "arm_yaw": arm_yaw,
        "arm_lift": arm_lift,
        "beam_obj": beam_obj,
        "lights": {
            "key": key_light,
            "rim_cool": rim_cool,
            "rim_warm": rim_warm,
            "front_fill": front_fill,
            "lanterns": lantern_lights,
        },
        "materials": {
            "bulbs": [m_bulb_0, m_bulb_1, m_bulb_2],
            "neon_red": m_neon_red,
            "neon_teal": m_neon_teal,
            "beam": m_beam,
            "lantern_glow": m_lamp_glow,
        },
    }
