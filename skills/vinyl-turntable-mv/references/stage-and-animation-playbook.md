# Stage & Animation Playbook

This playbook captures the choreography, timing, and seamless-loop mechanics distilled from a 68-second, 2,040-frame single-take turntable MV.

---

## 1. Frame-to-Time Single Source of Truth

Every script (audio analysis, stage animation, VU baking, FFmpeg muxing) MUST agree on one formula:

```python
frame = round(seconds * fps) + 1   # frame 1 == 0.000s
seconds = (frame - 1) / fps
```

Never mix 0-indexed and 1-indexed frame conversions. If rendering a mid-song excerpt (e.g., `0:37.000` to `1:45.000` at `30 fps`), set `scene.frame_start = 1111`, `scene.frame_end = 3150`, and pass `--start 1111 --end 3150` to both `vu_meter_baker.py` and `mux_master_mp4.py`.

---

## 2. The 3-Second Stylus Drop Ritual & Opening Hook

Starting a music video cold on the first sung word feels abrupt and breaks physical believability. Reserve **90 frames (3.0 s @ 30 fps)** before the first vocal cue:

| Sub-Phase | Relative Timing | Tonearm State | Vinyl & VU State | Audience Hook |
| :--- | :--- | :--- | :--- | :--- |
| **Idle Seam Hold** | `f_start .. +13` | Resting on velvet cradle (`a_rest`, `pitch_rest`) | Stationary empty vinyl; VU = `0.0` | Matches tail loop seam pixel-for-pixel |
| **Lift** | `+14 .. +25` | Lifts vertically to `pitch_hover = -0.024` | Stationary | Establishes damped mechanical weight |
| **Sweep** | `+25 .. +67` | Smooth `AUTO_CLAMPED` Bezier sweep `a_rest -> a_play` | Stationary | Optional tiny protagonist/prop tease enters |
| **Damped Drop** | `+67 .. +83` | Lowers `pitch_hover -> pitch_play (+0.058)` | Spin ramps up; VU fades in (`8 frames`) | Stylus kisses groove 7 frames before vocal |
| **First Vocal Cue** | `+90` | Locked on groove (`a_play`, `pitch_play`) | Full tempo spin + real WAV VU | First diorama element pops up on onset |

Use `anim_helpers.animate_tonearm_loop(...)` to generate both the lead-in drop and the symmetric tail return automatically.

---

## 3. Four Continuous Visual Lifelines

A single-take turntable MV feels static unless multiple motion frequencies layer continuously:

1. **Primary Narrative Actors**: Characters rigged with independent Empty pivots (`ArmL`, `ArmR`, `Weapon`, `Cape`) — add subtle beat-synced breathing/bobbing so actors never freeze between story beats.
2. **Spatial Guide / Thread**: One traveling motif (e.g., an origami crane, glowing ribbon, firefly, or paper airplane) that flies along Catmull-Rom splines between focal landmarks to direct the viewer's eye without camera cuts.
3. **Hardware Beat Lock**: The 16-bar front VU meter (`vu_meter_baker.py`) driven by dual-band WAV RMS (`0.18 * full_dB + 0.82 * soft_knee_bass_dB + transient_flux`) with fast attack (`0.72`), smooth release (`0.28`), and 4-frame decaying peak-hold.
4. **Ambient Secondary Motion**: Continuous 4D shader ripples on water, gently swaying boats/lanterns, fluttering flags, and warm window flicker.

---

## 4. Elastic Pop-Up & Recursive Visibility Discipline

When diorama buildings or props emerge from the vinyl, linear scaling looks robotic and un-hidden children cast stray black shadows on the empty record. Always use `anim_helpers.pop_overshoot`:

- **Pop timing**: `6–12 frames` snapped to beat or character onset frames (`in_up = 6..7`, `in_settle = 4..5`, `overshoot = 1.08..1.12`).
- **Base scale preservation**: Multiply `obj.scale` relative to its rest scale `s0` rather than assuming `(1, 1, 1)`.
- **Recursive `CONSTANT` visibility**: Keyframe `hide_viewport` AND `hide_render` on `[obj] + list(obj.children_recursive)` with `CONSTANT` interpolation (`f_in - 1 -> False`, `f_in -> True`, `f_out + out_dur + 1 -> False`).
- **3-Wave Retraction**: In the finale, fold/sink elements in 3 staggered directional waves (guide/small props → hero centerpiece → architecture/water) so the record empties cleanly ~40 frames before `frame_end`.

---

## 5. Single-Take Orbit Camera & Subtle Push-Ins

Resist rapid camera cuts — the magic of a miniature turntable diorama is believing it sits physically on a desk in front of you:

- Lock a balanced 3/4 hero orbit (`az ≈ 28°–30°`, `el ≈ 20°–23°`, `dist ≈ 6.5–6.8`, `lens ≈ 36–44 mm`, `f/2.8` shallow macro DoF focused near `(0, 0, 0.24)`).
- Limit camera motion to **2–3 restrained push-ins (≤ 10% distance reduction)** at major emotional climaxes (`6.70 -> 6.05`), easing smoothly back to exact base coordinates at least 60 frames before `frame_end`.
- Keep `cam.data.lens` **unkeyframed** so global framing tweaks require changing one number.

---

## 6. Blender 5.x Layered Actions Compatibility

Blender 5.0+ migrated Actions to **Layered Actions** (`action.layers -> strips -> channelbags -> fcurves`). Direct `action.fcurves` lookups silently return nothing or raise `AttributeError`. Always iterate through a unified helper:

```python
def iter_fcurves(id_block):
    ad = getattr(id_block, "animation_data", None)
    if not ad or not ad.action:
        return []
    act = ad.action
    if hasattr(act, "layers"):
        return [fc for ly in act.layers for st in ly.strips
                for cb in getattr(st, "channelbags", []) for fc in cb.fcurves]
    return list(getattr(act, "fcurves", []))
```

For dense per-frame curves (like 2,000-frame VU meters), insert frame 0 with `keyframe_insert` to let Blender initialize the Layer/Slot/Channelbag automatically, then bulk-populate the remaining points via `fc.keyframe_points.add(N - 1)` + `fc.keyframe_points.foreach_set("co", flat_coords)` — over **50× faster** than calling `keyframe_insert` in a loop.

---

## 7. Pixel-Perfect Seamless Loop Checklist

Before locking the animation milestone, verify every single channel matches identically at `frame_start` and `frame_end`:

- [ ] **Tonearm**: `yaw.rotation_euler.z == a_rest` and `lift.rotation_euler.y == pitch_rest`.
- [ ] **Vinyl & Platter**: Total rotation is an exact integer multiple of `2 * pi` (`revolutions * 360°`).
- [ ] **Stage Props & Actors**: Every temporary diorama object has `hide_render = True` at both `frame_start` and `frame_end`.
- [ ] **VU Meter**: All 16 LED bars evaluate to `obj.color[0] == 0.0` during `[f_start .. drop_frame - 4]` and `[empty_frame .. f_end]`.
- [ ] **Camera & Lights**: Exact base orbit transform, `dof.focus_distance`, and all light `energy` values equal at `frame_start` and `frame_end`.
- [ ] **Visual Proof**: Render `frame_start` and `frame_end` and compare pixel MAD (`mean(|A - B|) <= 0.5 / 255`).
