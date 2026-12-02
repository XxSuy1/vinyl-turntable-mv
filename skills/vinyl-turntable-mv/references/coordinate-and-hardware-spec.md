# Coordinate & Hardware Specification

This document defines the exact geometric envelope, radial clearance budget, gimbal inverse kinematics, and hardware shader bus used by `assets/templates/turntable_kit/turntable_hardware.py`. Keeping these numbers locked guarantees that any miniature diorama, outer lyric ring, and animated tonearm assemble with **zero clipping or floating**.

---

## 1. Master Spatial Envelope (`DEFAULT_COORDS`)

All dimensions are in Blender units (1 unit ≈ 10 cm miniature tabletop scale; miniature architecture inside the vinyl uses ~1:500 micro-scale).

| Component | Radial / XY Envelope | Z Range | Mechanical Role |
| :--- | :--- | :--- | :--- |
| Desk surface (`TT_Desk`) | `16.0 × 12.0` | `-0.590 .. -0.470` | Semi-matte backdrop table (`Roughness ~0.48`) |
| Four bronze feet (`TT_Plinth_Feet`) | Corners `(±1.28, -1.04 / +1.00)` | `-0.470 .. -0.388` | Grounds chassis cleanly on desk with shadow gap |
| Lower slate base + waist | `2.86 × 2.34` (`cy = -0.02`) | `-0.392 .. -0.292` | Stepped dark plinth tier |
| Piano lacquer cabinet | `W = 3.00` (`X: -1.50..+1.50`), `D = 2.48` (`Y: -1.26..+1.22`) | `-0.292 .. -0.072` | Holds front fascia, plaque, VU bay, watermark |
| Top rosewood deck | `2.98 × 2.46` (`cy = -0.02`) | `-0.065 .. -0.050` | Deck plane; hosts tonearm mount & right controls |
| **Recessed platter well** | Circle `r = 1.052` @ `(0, 0)` | `-0.065 .. -0.050` | Real 15 mm depression so platter sits *inside* deck |
| **Platter bronze rim** | `r = 1.000 .. 1.045` | `-0.050 .. +0.002` | Heavy stepped rim with 72 strobe dots; 7 mm well clearance |
| **Vinyl record disc** | `r = 0.000 .. 1.000` | `-0.020 .. 0.000` | Top flush at **`Z0 = 0.000`**; center label `r <= 0.320` |
| **Outer stage ring** *(optional)* | `r = 0.970 .. 1.300` | `+0.004 .. +0.012` | 8-sector carousel (`45°/sector`) for lyrics or vignette props |
| **Tonearm stylus landing** | `r = 1.318` @ `head_deg = 8.0°` | `z = +0.004` | Clears outer stage ring `r = 1.300` by `18 mm` |
| **Corner controls** | Knob `(1.24, -0.96)`, Toggle `(1.00, -1.07)`, Fader `(1.365, -0.60)` | `z >= -0.050` | Every control satisfies `sqrt(x^2 + y^2) > 1.38 > 1.33` |

### Why the `r = 1.300` / `1.318` / `1.380` Clearance Ladder Matters
- If your MV uses the **8-sector outer stage ring** (`r = 0.970..1.300`), place the stylus drop point at `head_r = 1.318` (or hide the stage ring and drop onto `head_r = 0.92` on the outer vinyl groove band).
- All right-front rotary knobs, switches, and pitch faders must keep their bounding circles strictly outside `r = 1.38` so rotating sectors, protruding lyric glyphs, or banners never collide with hardware controls.

---

## 2. Front Fascia & 16-Bar VU Hardware Bus

The front cabinet wall sits at `y = -1.260`, centered vertically at `z_mid = -0.182`:
- **Left 3D Title Plaque** (`x = -0.82`, `w = 0.64`): Recessed matte black lacquer plate (`Roughness = 0.68`, `Specular = 0.15`) + beveled extruded metallic-gold 3D font (`Emission = 0.55` so it remains legible in nocturnal moonlight without blooming).
- **Center 16-Bar Hardware VU Bay** (`x = +0.04`, `w = 0.78`): 15 bronze slot dividers separating 16 individually named mesh objects `TT_Plinth_VU_00` .. `TT_Plinth_VU_15`:
  - Bars `00..13` use `TT_VU_LED` (smoked dark amber when `obj.color[0] == 0.0`, warm antique gold `Emission = 4.8` when `1.0`).
  - Bars `14..15` use `TT_VU_LEDPeak` (dark ruby glass when `0.0`, crisp crimson peak `Emission = 5.5` when `1.0`).
- **ObjectInfo Shader Bus**: Both materials read `ShaderNodeObjectInfo -> Color -> SeparateColor -> R`. Keyframing `bar.color = (level, 1.0, 1.0, 1.0)` on index `0` animates 16 independent bars while sharing only **2 materials** — fast to evaluate and trivial to re-color!
- **Power Pilot Jewel** (`x = +0.58`) + **Right Maker Watermark** (`x = +0.96`).

---

## 3. Gimbal Tonearm Hierarchy & Exact Stylus Landing IK

Never rotate a single tonearm mesh on both Z and Y — Euler coupling twists the headshell sideways when lifting! Always separate yaw and pitch onto two nested Empty pivots:

```text
TT_Arm_Root  @ piv = (1.36, 1.08, -0.050)
 ├── TT_Arm_Base        (fixed pedestal + VTA ring + cueing arc)
 ├── TT_Arm_Rest        (velvet cradle aligned to a_rest)
 └── TT_Arm_Yaw         @ local (0, 0, +0.110)   <-- animate rotation_euler.z ONLY
      ├── TT_Arm_Post   (gimbal yoke & top jewel bearing)
      └── TT_Arm_Lift   @ local (0, 0, 0)        <-- animate rotation_euler.y ONLY
           ├── TT_Arm_Tube
           ├── TT_Arm_Counterweight
           ├── TT_Arm_Headshell
           └── TT_Arm_Stylus
```

### Exact Stylus Landing Formula
Given mount pivot `piv`, target landing radius `head_r`, target azimuth `head_deg`, playing pitch angle `pitch_play = 0.058 rad`, and desired world stylus height `z_stylus_world = 0.004`:

```python
head_xy = Vector((cos(head_rad) * head_r, sin(head_rad) * head_r, 0.0))
d_xy    = head_xy - Vector((piv.x, piv.y, 0.0))
arm_l   = d_xy.length
a_play  = atan2(d_xy.y, d_xy.x)
a_rest  = -pi / 2 + 0.14  # keeps headshell inside plinth X <= 1.50 while clearing record

dz_target   = z_stylus_world - (piv.z + z_yaw)
p_tip_local = Matrix.Rotation(-pitch_play, 3, 'Y') @ Vector((arm_l, 0.0, dz_target))
```

Constructing the stylus tip mesh strictly at `p_tip_local` in `TT_Arm_Lift` local space guarantees zero-millimeter landing error when `yaw.rotation_euler.z = a_play` and `lift.rotation_euler.y = pitch_play`.

---

## 4. Re-Skinning the Hardware for Any Music Genre

Pass `material_overrides` into `build_turntable(...)` to adapt the hardware instantly while keeping every mechanical clearance intact:

| Theme / Genre | `lacquer_dark` / `lacquer_light` | `bronze_dark` / `bronze_light` | `accent_rgb` | `led_gold_em` / `led_peak_em` |
| :--- | :--- | :--- | :--- | :--- |
| **Nocturnal Classical (Default)** | `(0.005, 0.007, 0.015)` / `(0.014, 0.019, 0.036)` | `(0.145, 0.105, 0.056)` / `(0.31, 0.218, 0.112)` | `(0.24, 0.015, 0.012)` Crimson | `(1.0, 0.68, 0.24)` / `(1.0, 0.14, 0.06)` |
| **Late-Night Jazz / Walnut Hi-Fi** | `(0.025, 0.012, 0.007)` / `(0.058, 0.028, 0.014)` | `(0.24, 0.19, 0.12)` / `(0.48, 0.39, 0.24)` Brass | `(0.04, 0.16, 0.11)` Forest | `(1.0, 0.72, 0.30)` / `(1.0, 0.22, 0.08)` |
| **Cyberpunk / Synthwave** | `(0.008, 0.008, 0.014)` / `(0.018, 0.020, 0.032)` | `(0.12, 0.13, 0.16)` / `(0.26, 0.29, 0.35)` Gunmetal | `(0.02, 0.22, 0.28)` Cyan | `(0.15, 0.85, 1.0)` / `(1.0, 0.12, 0.45)` |
| **Warm Lo-Fi / Kyoto Teahouse** | `(0.045, 0.028, 0.016)` / `(0.095, 0.060, 0.034)` | `(0.18, 0.14, 0.09)` / `(0.34, 0.26, 0.16)` Patina | `(0.10, 0.18, 0.14)` Matcha | `(1.0, 0.78, 0.42)` / `(0.95, 0.32, 0.14)` |
