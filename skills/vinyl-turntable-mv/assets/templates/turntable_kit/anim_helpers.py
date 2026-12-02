"""Blender 5.x Layered Action / 4.x compatible animation & cinematography helpers.

Provides deterministic keyframing utilities distilled from a 68-second seamless-loop
turntable MV pipeline:
- Layered Action & legacy ``action.fcurves`` traversal
- Step-interpolated recursive visibility (``vis_step``) preventing child shadow leaks
- Elastic pop-up / retract overshoot (``pop_overshoot``) preserving inherent base scale
- ObjectInfo-driven emissive fade materials (``fade_emissive_mat``)
- 3-second stylus drop ritual & seamless loop return (``animate_tonearm_loop``)
- Integer-revolution vinyl platter spin (``animate_platter_spin``) for pixel-exact loop seams
- Orbit camera rig with lens decoupled from keyframes (``setup_orbit_camera``)
- Nocturnal moonlight + warm-gold accent lighting rig (``setup_night_lighting``)
"""

from __future__ import annotations

import math
from typing import Sequence

import bpy
from mathutils import Vector


# ====================================================================== Layered Action / FCurve Utilities
def iter_fcurves(id_block) -> list:
    """Return all F-curves on ``id_block`` across Blender 5.x Layered Actions and 4.x legacy Actions."""
    ad = getattr(id_block, "animation_data", None)
    if not ad or not ad.action:
        return []
    act = ad.action
    if hasattr(act, "layers"):
        out = []
        for ly in act.layers:
            for st in ly.strips:
                for cb in getattr(st, "channelbags", []):
                    out.extend(list(cb.fcurves))
        return out
    return list(getattr(act, "fcurves", []))


def set_interp(id_block, data_path: str | None = None, interp: str = "BEZIER", handle: str | None = "AUTO_CLAMPED") -> None:
    for fc in iter_fcurves(id_block):
        if data_path is not None and fc.data_path != data_path:
            continue
        for kp in fc.keyframe_points:
            kp.interpolation = interp
            if interp == "BEZIER" and handle:
                kp.handle_left_type = handle
                kp.handle_right_type = handle


def key_prop(obj, path: str, frame: int, value, index: int = -1) -> None:
    setattr(obj, path, value)
    obj.keyframe_insert(path, frame=frame, index=index)


def vis_step(obj, pairs: Sequence[tuple[int, bool]], recursive: bool = True) -> None:
    """Keyframe ``hide_viewport`` and ``hide_render`` with CONSTANT interpolation to avoid frame flicker."""
    targets = ([obj] + list(obj.children_recursive)) if recursive else [obj]
    for tgt in targets:
        for f, visible in pairs:
            tgt.hide_render = not visible
            tgt.hide_viewport = not visible
            tgt.keyframe_insert("hide_render", frame=f)
            tgt.keyframe_insert("hide_viewport", frame=f)
        set_interp(tgt, "hide_render", "CONSTANT", handle=None)
        set_interp(tgt, "hide_viewport", "CONSTANT", handle=None)


def pop_overshoot(
    obj,
    f_in: int,
    f_out: int | None = None,
    *,
    frame_start: int = 1,
    mode: str = "z",
    in_up: int = 7,
    in_settle: int = 5,
    out_dur: int = 6,
    overshoot: float = 1.10,
) -> None:
    """Elastic pop-up & retract animation preserving base scale and recursively syncing child visibility."""
    s0 = Vector(obj.scale)
    if s0.length < 1e-4:
        s0 = Vector((1.0, 1.0, 1.0))

    fs_vis = min(frame_start, f_in - 1)
    pairs = [(fs_vis, False), (f_in - 1, False), (f_in, True)]
    if f_out is not None:
        pairs.append((f_out + out_dur + 1, False))
    vis_step(obj, pairs, recursive=True)

    if mode == "z":
        s_lo = (s0.x, s0.y, max(0.002, s0.z * 0.02))
        s_hi = (s0.x, s0.y, s0.z * overshoot)
    else:
        s_lo = (s0.x * 0.04, s0.y * 0.04, s0.z * 0.04)
        s_hi = (s0.x * overshoot, s0.y * overshoot, s0.z * overshoot)
    s_base = (s0.x, s0.y, s0.z)

    key_prop(obj, "scale", f_in, s_lo)
    key_prop(obj, "scale", f_in + in_up, s_hi)
    key_prop(obj, "scale", f_in + in_up + in_settle, s_base)
    if f_out is not None:
        key_prop(obj, "scale", f_out, s_base)
        key_prop(obj, "scale", f_out + out_dur, s_lo)
    set_interp(obj, "scale", "BEZIER", "AUTO_CLAMPED")


def fade_emissive_mat(name: str, color: tuple[float, float, float], strength: float):
    """Create a transparent-to-emissive shader driven by ``obj.color[0]`` in [0..1] (Cycles AgX ready)."""
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix = nt.nodes.new("ShaderNodeMixShader")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*color, 1.0)
    em.inputs["Strength"].default_value = strength
    oi = nt.nodes.new("ShaderNodeObjectInfo")
    sp = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(oi.outputs["Color"], sp.inputs[0])
    nt.links.new(sp.outputs[0], mix.inputs["Fac"])
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    return m


# ====================================================================== Tonearm Drop Ritual & Seamless Loop
def animate_tonearm_loop(
    arm_res: dict,
    *,
    frame_start: int = 1,
    frame_end: int = 300,
    drop_frame: int = 84,
    lift_start: int | None = None,
) -> dict:
    """Animate an unhurried tonearm lift -> sweep -> damped needle drop -> tail return loop.

    Guarantees ``pose(frame_start) == pose(frame_end)`` at rest on the velvet cradle.
    """
    yaw = arm_res["yaw"]
    lift = arm_res["lift"]
    a_rest = float(arm_res["a_rest"])
    a_play = float(arm_res["a_play"])
    p_rest = float(arm_res["pitch_rest"])
    p_hover = float(arm_res["pitch_hover"])
    p_play = float(arm_res["pitch_play"])

    for o in (yaw, lift):
        o.animation_data_clear()

    # Lead-in timing relative to frame_start & drop_frame
    f_idle_end = max(frame_start + 8, drop_frame - 70)
    f_lifted = max(f_idle_end + 8, drop_frame - 58)
    f_over_groove = max(f_lifted + 16, drop_frame - 16)

    # Tail return timing relative to frame_end
    f_lift_start = lift_start if lift_start is not None else (frame_end - 30)
    f_lift_up = f_lift_start + 5
    f_back_over = min(frame_end - 4, f_lift_up + 18)
    f_rest_done = min(frame_end - 2, f_back_over + 4)

    # Yaw (Z-axis)
    for f, ang in (
        (frame_start, a_rest),
        (f_idle_end, a_rest),
        (f_lifted, a_rest),
        (f_over_groove, a_play),
        (drop_frame, a_play),
        (f_lift_start, a_play),
        (f_lift_up, a_play),
        (f_back_over, a_rest),
        (frame_end, a_rest),
    ):
        key_prop(yaw, "rotation_euler", f, (0.0, 0.0, ang))
    set_interp(yaw, "rotation_euler", "BEZIER", "AUTO_CLAMPED")

    # Lift pitch (Y-axis)
    for f, pitch in (
        (frame_start, p_rest),
        (f_idle_end, p_rest),
        (f_lifted, p_hover),
        (f_over_groove, p_hover),
        (drop_frame, p_play),
        (f_lift_start, p_play),
        (f_lift_up, p_hover),
        (f_back_over, p_hover),
        (f_rest_done, p_rest),
        (frame_end, p_rest),
    ):
        key_prop(lift, "rotation_euler", f, (0.0, pitch, 0.0))
    set_interp(lift, "rotation_euler", "BEZIER", "AUTO_CLAMPED")

    return {"drop_frame": drop_frame, "lift_start": f_lift_start, "rest_done": f_rest_done}


def animate_platter_spin(
    vinyl_obj,
    *,
    frame_start: int = 1,
    spin_start: int = 84,
    spin_stop: int = 266,
    frame_end: int = 300,
    revolutions: int = 4,
    clockwise: bool = True,
) -> None:
    """Spin vinyl an EXACT integer number of revolutions so start & end frame angles match pixel-for-pixel."""
    vinyl_obj.animation_data_clear()
    sgn = -1.0 if clockwise else 1.0
    total_rad = sgn * 2.0 * math.pi * float(revolutions)
    key_prop(vinyl_obj, "rotation_euler", frame_start, (0.0, 0.0, 0.0))
    key_prop(vinyl_obj, "rotation_euler", spin_start, (0.0, 0.0, 0.0))
    key_prop(vinyl_obj, "rotation_euler", spin_stop, (0.0, 0.0, total_rad))
    key_prop(vinyl_obj, "rotation_euler", frame_end, (0.0, 0.0, total_rad))
    set_interp(vinyl_obj, "rotation_euler", "BEZIER", "AUTO_CLAMPED")


# ====================================================================== Cinematography & Nocturnal Lighting
def orbit_location(target: Sequence[float], az_deg: float, el_deg: float, dist: float) -> Vector:
    t = Vector(target)
    a = math.radians(az_deg)
    e = math.radians(el_deg)
    return t + Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))) * dist


def setup_orbit_camera(
    scene,
    *,
    name: str = "TT_Cam_Main",
    target=(-0.10, 0.04, 0.14),
    az_deg: float = 28.0,
    el_deg: float = 22.0,
    dist: float = 6.60,
    lens: float = 40.0,
    fstop: float = 2.8,
    focus_point=(0.0, 0.0, 0.12),
    col=None,
):
    """Create main orbit camera keeping ``cam.data.lens`` unkeyframed for painless focal-length tweaks."""
    target_col = col or scene.collection
    cd = bpy.data.cameras.get(name) or bpy.data.cameras.new(name)
    cd.lens = lens
    cd.sensor_width = 36.0
    cd.clip_start = 0.05
    cd.clip_end = 200.0
    cd.dof.use_dof = True
    cd.dof.aperture_fstop = fstop
    cd.animation_data_clear()

    cam = bpy.data.objects.get(name)
    if cam is None or cam.type != "CAMERA":
        cam = bpy.data.objects.new(name, cd)
        target_col.objects.link(cam)
    else:
        cam.data = cd
        cam.animation_data_clear()

    loc = orbit_location(target, az_deg, el_deg, dist)
    cam.location = loc
    cam.rotation_euler = (Vector(target) - loc).to_track_quat("-Z", "Y").to_euler()
    cd.dof.focus_distance = (loc - Vector(focus_point)).length
    scene.camera = cam
    return cam


def setup_night_lighting(scene, *, col=None) -> dict:
    """Configure Cycles + AgX color management and calibrated 70/25/5 nocturnal moonlight rig."""
    target_col = col or scene.collection
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 96
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.02
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 4
    scene.cycles.transparent_max_bounces = 16
    scene.cycles.volume_bounces = 0

    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Punchy"
    except Exception:
        scene.view_settings.view_transform = "Filmic"
    scene.view_settings.exposure = 0.0

    if scene.world is None:
        scene.world = bpy.data.worlds.new("TT_NightWorld")
    scene.world.use_nodes = True
    bg = next((n for n in scene.world.node_tree.nodes if n.type == "BACKGROUND"), None)
    if bg:
        bg.inputs[0].default_value = (0.008, 0.014, 0.032, 1.0)
        bg.inputs[1].default_value = 0.42

    def _area(lname, loc, tgt, energy, color, size=2.0, size_y=None):
        ld = bpy.data.lights.new(lname, "AREA")
        ld.energy = energy
        ld.color = color
        if size_y is not None:
            ld.shape = "RECTANGLE"
            ld.size = size
            ld.size_y = size_y
        else:
            ld.shape = "DISK"
            ld.size = size
        lo = bpy.data.objects.new(lname, ld)
        target_col.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        return lo

    lights = {
        "moon_key": _area("TT_Moon_Key", (-2.6, -2.5, 2.45), (0.0, 0.0, 0.15), 135.0, (0.64, 0.78, 1.00), size=2.6),
        "moon_rim": _area("TT_Moon_Rim", (1.6, 3.2, 2.80), (0.0, 0.0, 0.20), 260.0, (0.50, 0.80, 1.00), size=1.8),
        "front_fill": _area("TT_Plinth_FrontFill", (0.35, -3.15, 0.18), (0.0, -1.22, -0.22), 62.0, (1.00, 0.94, 0.86), size=2.4, size_y=0.65),
        "violet_fill": _area("TT_Violet_Fill", (2.6, -2.1, 1.25), (0.0, 0.0, 0.12), 34.0, (0.42, 0.36, 0.72), size=3.0),
    }
    return lights
