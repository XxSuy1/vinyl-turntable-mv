"""Song-agnostic 3-band audio animation, camera-cut & 3D field-dissolve driver for Blender 5.x / 4.x.

Key capabilities:
1. Loads 30 fps 3-band audio energy (``rms``, ``bass``, ``mid``, ``vocal``, ``high``, ``onset_flux``)
   and beat frames from ``extract_3band_energy.py`` JSON files, or synthesizes a clean demo curve
   when no audio files are supplied.
2. C2 smooth-step and loop-safe envelopes guaranteeing exact ``frame_start == frame_end`` closure.
3. Blender 5.x Layered Action (``layers -> strips -> channelbags -> fcurves``) and 4.x legacy Action
   fast keyframe baking via ``foreach_set``.
4. Zero-smear multi-camera switching via ``scene.timeline_markers`` (prevents Cycles Motion Blur
   teleport artifacts across cut frames).
5. World-space 3D spherical + Perlin noise dissolve shader injection driven by a native C++
   ``AVERAGE`` driver (works safely without ``--enable-autoexec``).
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

try:
    import bpy
except ImportError:  # Allows importing math/audio helpers outside Blender for unit tests
    bpy = None  # type: ignore[assignment]


# ====================================================================== 1. Math & Loop Envelopes

def clamp(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return lo if x < lo else (hi if x > hi else x)


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def smooth_step(t: float, t0: float = 0.0, t1: float = 1.0) -> float:
    """C1 Hermite smoothstep (supports reverse intervals when t0 > t1)."""
    if abs(t1 - t0) < 1e-9:
        return 1.0 if t >= t0 else 0.0
    x = clamp((t - t0) / (t1 - t0), 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x)


def smoother_step(t: float, t0: float = 0.0, t1: float = 1.0) -> float:
    """C2 quintic smoothstep with zero first and second derivatives at endpoints."""
    if abs(t1 - t0) < 1e-9:
        return 1.0 if t >= t0 else 0.0
    x = clamp((t - t0) / (t1 - t0), 0.0, 1.0)
    return x * x * x * (x * (x * 6.0 - 15.0) + 10.0)


def loop_envelope(
    frame: float,
    frame_start: int = 1,
    frame_end: int = 300,
    fade_in: int = 18,
    fade_out: int = 18,
) -> float:
    """Multiply beat-reactive modulation by this envelope to lock exact f_start == f_end closure."""
    if frame <= frame_start or frame >= frame_end:
        return 0.0
    a = smoother_step(frame, frame_start, frame_start + max(1, fade_in))
    b = 1.0 - smoother_step(frame, frame_end - max(1, fade_out), frame_end)
    return clamp(a * b, 0.0, 1.0)


def window_envelope(
    frame: float,
    f_in_0: float,
    f_in_1: float,
    f_out_0: float,
    f_out_1: float,
) -> float:
    """C2 plateau window: 0 -> 1 on [f_in_0..f_in_1], 1 on plateau, 1 -> 0 on [f_out_0..f_out_1]."""
    if frame <= f_in_0 or frame >= f_out_1:
        return 0.0
    return clamp(smoother_step(frame, f_in_0, f_in_1) * (1.0 - smoother_step(frame, f_out_0, f_out_1)), 0.0, 1.0)


def beat_pulse(
    frame: float,
    fps: float = 30.0,
    bpm: float = 84.0,
    sharpness: float = 3.2,
    phase_offset: float = 0.0,
) -> float:
    """Smooth rhythmic beat impulse in [0..1] peaking cleanly on each beat."""
    beats_per_sec = max(1e-3, bpm / 60.0)
    t = max(0.0, (frame - 1.0) / max(1.0, fps))
    ph = (t * beats_per_sec + phase_offset) % 1.0
    # Fast attack, exponential musical release
    if ph < 0.08:
        return smoother_step(ph, 0.0, 0.08)
    return math.exp(-sharpness * (ph - 0.08))


# ====================================================================== 2. 3-Band Audio Loading & Fallback

def _fit_array(vals: Sequence[float], n_frames: int) -> List[float]:
    arr = [clamp(float(v), 0.0, 1.0) for v in vals]
    if not arr:
        return [0.0] * n_frames
    if len(arr) >= n_frames:
        return arr[:n_frames]
    return arr + [arr[-1]] * (n_frames - len(arr))


def make_synthetic_audio(n_frames: int = 300, fps: int = 30, bpm: float = 84.0) -> Dict:
    """Generate a musically structured 3-band demo envelope when no audio JSON is supplied."""
    beat_interval = 60.0 / max(20.0, bpm)
    beats_frame: List[int] = []
    t = 0.0
    dur = n_frames / float(fps)
    while t <= dur:
        bf = int(round(t * fps)) + 1
        if 1 <= bf <= n_frames:
            beats_frame.append(bf)
        t += beat_interval

    rms, bass, mid, vocal, high, onset = [], [], [], [], [], []
    for f in range(1, n_frames + 1):
        u = (f - 1) / max(1.0, float(n_frames - 1))
        # Quiet intro/outro, warm verse, dramatic climax peak around u=0.62..0.88
        arc = (
            0.12
            + 0.35 * window_envelope(u, 0.06, 0.16, 0.88, 0.96)
            + 0.53 * window_envelope(u, 0.56, 0.66, 0.86, 0.94)
        )
        p_main = beat_pulse(f, fps=fps, bpm=bpm, sharpness=3.6)
        p_off = beat_pulse(f, fps=fps, bpm=bpm, sharpness=4.8, phase_offset=0.5)
        env = loop_envelope(f, 1, n_frames, max(8, n_frames // 20), max(8, n_frames // 20))
        b = clamp(env * arc * (0.28 + 0.72 * p_main))
        m = clamp(env * arc * (0.40 + 0.45 * (0.5 + 0.5 * math.sin(2.0 * math.pi * u * 6.0)) + 0.15 * p_main))
        v = clamp(env * arc * (0.35 + 0.65 * (0.5 + 0.5 * math.sin(2.0 * math.pi * u * 4.0 - 0.5))))
        h = clamp(env * arc * (0.18 + 0.52 * p_main + 0.30 * p_off))
        o = clamp(env * arc * (p_main ** 1.8))
        r = clamp(0.4 * b + 0.4 * m + 0.2 * h)
        rms.append(r)
        bass.append(b)
        mid.append(m)
        vocal.append(v)
        high.append(h)
        onset.append(o)

    return {
        "fps": int(fps),
        "bpm": float(bpm),
        "beat_interval_sec": beat_interval,
        "n_frames": int(n_frames),
        "beats_frame": beats_frame,
        "rms": rms,
        "bass": bass,
        "mid": mid,
        "vocal": vocal,
        "high": high,
        "onset_flux": onset,
    }


def load_3band_audio(
    energy_json: Optional[Path] = None,
    beats_json: Optional[Path] = None,
    n_frames: int = 300,
    fps: int = 30,
    default_bpm: float = 84.0,
) -> Dict:
    """Load 3-band energy + beat JSONs aligned to ``n_frames``; falls back to synthetic demo if missing."""
    if energy_json is None or not Path(energy_json).is_file():
        return make_synthetic_audio(n_frames=n_frames, fps=fps, bpm=default_bpm)

    e_raw = json.loads(Path(energy_json).read_text(encoding="utf-8"))
    b_raw = json.loads(Path(beats_json).read_text(encoding="utf-8")) if (beats_json and Path(beats_json).is_file()) else {}

    bpm = float(b_raw.get("estimated_bpm", e_raw.get("bpm", default_bpm)))
    eff_fps = int(e_raw.get("fps", fps))
    beats_frame = sorted(
        int(bf) for bf in b_raw.get("beats_frame", e_raw.get("beats_frame", [])) if 1 <= int(bf) <= n_frames
    )
    data = {
        "fps": eff_fps,
        "bpm": bpm,
        "beat_interval_sec": 60.0 / max(20.0, bpm),
        "n_frames": int(n_frames),
        "beats_frame": beats_frame,
    }
    for band in ("rms", "bass", "mid", "vocal", "high", "onset_flux"):
        data[band] = _fit_array(e_raw.get(band, []), n_frames)
    return data


def sample_band(audio: Dict, band: str, frame: float, smooth_radius: int = 0) -> float:
    """Safely sample 1-based frame energy from ``audio[band]`` with optional triangular smoothing."""
    arr = audio[band]
    n = len(arr)
    idx = max(0, min(n - 1, int(round(frame)) - 1))
    if smooth_radius <= 0:
        return arr[idx]
    j0 = max(0, idx - smooth_radius)
    j1 = min(n - 1, idx + smooth_radius)
    acc = 0.0
    wsum = 0.0
    for j in range(j0, j1 + 1):
        w = float(smooth_radius + 1 - abs(j - idx))
        acc += arr[j] * w
        wsum += w
    return acc / wsum if wsum > 0.0 else arr[idx]


# ====================================================================== 3. Blender 5.x / 4.x Keyframe Bakers

def _iter_fcurves(id_block) -> list:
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


def _find_fcurve(id_block, data_path: str, index: int = 0):
    for fc in _iter_fcurves(id_block):
        if fc.data_path == data_path and (index < 0 or fc.array_index == index):
            return fc
    return None


def bake_scalar_curve(
    id_block,
    data_path: str,
    samples: Sequence[Tuple[int, float]],
    *,
    index: int = -1,
    interpolation: str = "LINEAR",
) -> None:
    """Fast-bake scalar keyframes on any Blender ID block (5.x Layered Actions + 4.x compatible)."""
    if not samples:
        return
    f0, v0 = samples[0]
    if index >= 0:
        prop = getattr(id_block, data_path)
        prop[index] = float(v0)
        id_block.keyframe_insert(data_path=data_path, index=index, frame=float(f0))
    else:
        setattr(id_block, data_path, float(v0))
        id_block.keyframe_insert(data_path=data_path, frame=float(f0))

    fc = _find_fcurve(id_block, data_path, index if index >= 0 else 0)
    if fc is None:
        for f, v in samples[1:]:
            if index >= 0:
                getattr(id_block, data_path)[index] = float(v)
                id_block.keyframe_insert(data_path=data_path, index=index, frame=float(f))
            else:
                setattr(id_block, data_path, float(v))
                id_block.keyframe_insert(data_path=data_path, frame=float(f))
        return

    n = len(samples)
    if len(fc.keyframe_points) < n:
        fc.keyframe_points.add(n - len(fc.keyframe_points))
    flat = [0.0] * (2 * n)
    for i, (f, v) in enumerate(samples):
        flat[2 * i] = float(f)
        flat[2 * i + 1] = float(v)
    fc.keyframe_points.foreach_set("co", flat)
    for kp in fc.keyframe_points:
        kp.interpolation = interpolation
    fc.update()


def bake_color_curve(
    node_input,
    samples: Sequence[Tuple[int, Tuple[float, float, float, float]]],
    *,
    interpolation: str = "LINEAR",
) -> None:
    """Bake RGBA color keyframes on a shader node socket (e.g. Emission Color)."""
    for f, rgba in samples:
        node_input.default_value = rgba
        node_input.keyframe_insert("default_value", frame=float(f))
    if node_input.id_data is not None:
        for fc in _iter_fcurves(node_input.id_data):
            if node_input.path_from_id("default_value") in fc.data_path:
                for kp in fc.keyframe_points:
                    kp.interpolation = interpolation


def bake_transform_curve(
    obj,
    samples: Sequence[Tuple[int, Tuple[float, float, float]]],
    *,
    data_path: str = "location",
    interpolation: str = "LINEAR",
) -> None:
    """Fast-bake 3-axis location/rotation_euler/scale curves across Blender 5.x/4.x."""
    for axis in range(3):
        axis_samples = [(f, float(vec[axis])) for f, vec in samples]
        bake_scalar_curve(obj, data_path, axis_samples, index=axis, interpolation=interpolation)


# ====================================================================== 4. Zero-Smear Multi-Camera Marker Cuts

def bind_camera_cuts(scene, cut_schedule: Sequence[Tuple[int, str, str]]) -> List[str]:
    """Bind independent camera objects to ``scene.timeline_markers`` for zero Motion-Blur cut smear.

    Args:
        scene: Active Blender Scene.
        cut_schedule: Sequence of ``(frame, camera_object_name, marker_name)``.

    Returns:
        List of bound marker descriptions.
    """
    scene.timeline_markers.clear()
    bound: List[str] = []
    for frame, cam_name, marker_name in sorted(cut_schedule, key=lambda x: x[0]):
        cam = bpy.data.objects.get(cam_name)
        if cam is None or cam.type != "CAMERA":
            raise KeyError(f"Camera {cam_name!r} not found for timeline marker {marker_name!r}")
        mk = scene.timeline_markers.new(name=marker_name, frame=int(frame))
        mk.camera = cam
        bound.append(f"f{int(frame):04d}:{cam_name}")
    if cut_schedule:
        first_cam = bpy.data.objects.get(cut_schedule[0][1])
        if first_cam is not None:
            scene.camera = first_cam
    return bound


# ====================================================================== 5. Native C++ AVERAGE 3D-Noise Field Dissolve

def inject_field_dissolve(
    mat,
    ctrl_obj_name: str,
    *,
    mode: str = "GROW",
    center: Tuple[float, float, float] = (0.0, 0.0, 0.0),
    max_radius: float = 0.85,
    noise_scale: float = 7.5,
    noise_amp: float = 0.22,
    edge_width: float = 0.08,
    edge_color: Tuple[float, float, float] = (1.0, 0.58, 0.16),
    edge_strength: float = 6.5,
) -> None:
    """Inject a world-space 3D spherical + Perlin noise dissolve into ``mat``.

    Driven by ``ctrl_obj.scale.x`` in [0..1] via a native C++ ``AVERAGE`` driver (no Python
    expression, safe even when ``--enable-autoexec`` is disabled):
    - ``progress == 0.0`` -> 100% transparent, zero glow leak.
    - ``progress == 1.0`` -> 100% original shader intact.
    - ``0 < progress < 1`` -> organic glowing 3D dissolution front (``GROW`` / ``REBUILD`` / ``BURN`` / ``ERODE``).
    """
    if mat is None or not mat.use_nodes:
        return
    nt = mat.node_tree
    out_node = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
    if out_node is None or not out_node.inputs["Surface"].is_linked:
        return
    orig_socket = out_node.inputs["Surface"].links[0].from_socket

    # Avoid double-injection
    if nt.nodes.get("FD_Progress"):
        return

    val_prog = nt.nodes.new("ShaderNodeValue")
    val_prog.name = "FD_Progress"
    val_prog.outputs[0].default_value = 1.0

    # Native C++ AVERAGE driver reading ctrl_obj.scale.x
    drv = val_prog.outputs[0].driver_add("default_value").driver
    drv.type = "AVERAGE"
    var = drv.variables.new()
    var.name = "p"
    var.type = "TRANSFORMS"
    tgt = var.targets[0]
    tgt.id = bpy.data.objects.get(ctrl_obj_name)
    tgt.transform_type = "SCALE_X"
    tgt.transform_space = "LOCAL_SPACE"

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    vec_sub = nt.nodes.new("ShaderNodeVectorMath")
    vec_sub.operation = "SUBTRACT"
    vec_sub.inputs[1].default_value = center
    nt.links.new(tex_coord.outputs["Object"], vec_sub.inputs[0])

    vec_len = nt.nodes.new("ShaderNodeVectorMath")
    vec_len.operation = "LENGTH"
    nt.links.new(vec_sub.outputs["Vector"], vec_len.inputs[0])

    norm_r = nt.nodes.new("ShaderNodeMath")
    norm_r.operation = "DIVIDE"
    norm_r.inputs[1].default_value = max(0.05, float(max_radius))
    nt.links.new(vec_len.outputs["Value"], norm_r.inputs[0])

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = float(noise_scale)
    noise.inputs["Detail"].default_value = 4.0
    noise.inputs["Roughness"].default_value = 0.55
    nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])

    n_bias = nt.nodes.new("ShaderNodeMath")
    n_bias.operation = "SUBTRACT"
    n_bias.inputs[1].default_value = 0.5
    nt.links.new(noise.outputs["Fac"], n_bias.inputs[0])

    n_scaled = nt.nodes.new("ShaderNodeMath")
    n_scaled.operation = "MULTIPLY"
    n_scaled.inputs[1].default_value = float(noise_amp)
    nt.links.new(n_bias.outputs["Value"], n_scaled.inputs[0])

    field = nt.nodes.new("ShaderNodeMath")
    field.operation = "ADD"
    nt.links.new(norm_r.outputs["Value"], field.inputs[0])
    nt.links.new(n_scaled.outputs["Value"], field.inputs[1])

    # Threshold sweep across [-edge_width - noise_amp .. 1.0 + edge_width + noise_amp]
    margin = float(edge_width) + float(noise_amp) + 0.08
    thresh = nt.nodes.new("ShaderNodeMapRange")
    thresh.clamp = False
    thresh.inputs["From Min"].default_value = 0.0
    thresh.inputs["From Max"].default_value = 1.0
    thresh.inputs["To Min"].default_value = -margin
    thresh.inputs["To Max"].default_value = 1.0 + margin
    nt.links.new(val_prog.outputs[0], thresh.inputs["Value"])

    # delta = thresh - field (positive means visible for GROW/REBUILD)
    delta = nt.nodes.new("ShaderNodeMath")
    delta.operation = "SUBTRACT"
    if mode.upper() in ("BURN", "ERODE"):
        # Erode inward from outer perimeter toward center
        nt.links.new(field.outputs["Value"], delta.inputs[1])
        nt.links.new(thresh.outputs["Result"], delta.inputs[0])
    else:
        nt.links.new(thresh.outputs["Result"], delta.inputs[0])
        nt.links.new(field.outputs["Value"], delta.inputs[1])

    mask_vis = nt.nodes.new("ShaderNodeMapRange")
    mask_vis.clamp = True
    mask_vis.inputs["From Min"].default_value = 0.0
    mask_vis.inputs["From Max"].default_value = max(0.01, float(edge_width))
    mask_vis.inputs["To Min"].default_value = 0.0
    mask_vis.inputs["To Max"].default_value = 1.0
    nt.links.new(delta.outputs["Value"], mask_vis.inputs["Value"])

    # Glowing dissolution front band where 0 < delta < edge_width
    edge_band = nt.nodes.new("ShaderNodeMapRange")
    edge_band.clamp = True
    edge_band.inputs["From Min"].default_value = 0.0
    edge_band.inputs["From Max"].default_value = max(0.015, float(edge_width) * 1.35)
    edge_band.inputs["To Min"].default_value = 1.0
    edge_band.inputs["To Max"].default_value = 0.0
    nt.links.new(delta.outputs["Value"], edge_band.inputs["Value"])

    edge_gate = nt.nodes.new("ShaderNodeMath")
    edge_gate.operation = "MULTIPLY"
    nt.links.new(mask_vis.outputs["Result"], edge_gate.inputs[0])
    nt.links.new(edge_band.outputs["Result"], edge_gate.inputs[1])

    # Zero glow cleanly at endpoints progress <= 0.01 or >= 0.99
    ep_lo = nt.nodes.new("ShaderNodeMapRange")
    ep_lo.clamp = True
    ep_lo.inputs["From Min"].default_value = 0.005
    ep_lo.inputs["From Max"].default_value = 0.04
    nt.links.new(val_prog.outputs[0], ep_lo.inputs["Value"])

    ep_hi = nt.nodes.new("ShaderNodeMapRange")
    ep_hi.clamp = True
    ep_hi.inputs["From Min"].default_value = 0.96
    ep_hi.inputs["From Max"].default_value = 0.995
    ep_hi.inputs["To Min"].default_value = 1.0
    ep_hi.inputs["To Max"].default_value = 0.0
    nt.links.new(val_prog.outputs[0], ep_hi.inputs["Value"])

    ep_env = nt.nodes.new("ShaderNodeMath")
    ep_env.operation = "MULTIPLY"
    nt.links.new(ep_lo.outputs["Result"], ep_env.inputs[0])
    nt.links.new(ep_hi.outputs["Result"], ep_env.inputs[1])

    edge_final = nt.nodes.new("ShaderNodeMath")
    edge_final.operation = "MULTIPLY"
    nt.links.new(edge_gate.outputs["Value"], edge_final.inputs[0])
    nt.links.new(ep_env.outputs["Value"], edge_final.inputs[1])

    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*edge_color, 1.0)
    em.inputs["Strength"].default_value = float(edge_strength)

    mix_edge = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(edge_final.outputs["Value"], mix_edge.inputs["Fac"])
    nt.links.new(orig_socket, mix_edge.inputs[1])
    nt.links.new(em.outputs[0], mix_edge.inputs[2])

    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix_vis = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(mask_vis.outputs["Result"], mix_vis.inputs["Fac"])
    nt.links.new(tr.outputs[0], mix_vis.inputs[1])
    nt.links.new(mix_edge.outputs[0], mix_vis.inputs[2])

    nt.links.new(mix_vis.outputs[0], out_node.inputs["Surface"])


def inject_collection_dissolve(
    objects: Iterable,
    ctrl_obj_name: str,
    *,
    mode: str = "GROW",
    center: Tuple[float, float, float] = (0.0, 0.0, 0.0),
    max_radius: float = 0.85,
    edge_color: Tuple[float, float, float] = (1.0, 0.58, 0.16),
    edge_strength: float = 6.5,
    clone_materials: bool = True,
) -> int:
    """Apply ``inject_field_dissolve`` across every mesh material in ``objects`` safely."""
    cloned: Dict[str, object] = {}
    count = 0
    for obj in objects:
        if obj is None or obj.type != "MESH" or not obj.data:
            continue
        for slot in obj.material_slots:
            mat = slot.material
            if mat is None:
                continue
            if clone_materials:
                key = f"{mat.name}__FD_{ctrl_obj_name}"
                if key not in cloned:
                    m_copy = mat.copy()
                    m_copy.name = key
                    inject_field_dissolve(
                        m_copy,
                        ctrl_obj_name,
                        mode=mode,
                        center=center,
                        max_radius=max_radius,
                        edge_color=edge_color,
                        edge_strength=edge_strength,
                    )
                    cloned[key] = m_copy
                    count += 1
                slot.material = cloned[key]
            else:
                inject_field_dissolve(
                    mat,
                    ctrl_obj_name,
                    mode=mode,
                    center=center,
                    max_radius=max_radius,
                    edge_color=edge_color,
                    edge_strength=edge_strength,
                )
                count += 1
    return count
