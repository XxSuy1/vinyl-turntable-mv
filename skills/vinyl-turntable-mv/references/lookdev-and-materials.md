# Lookdev & Materials Guide (Cycles + AgX)

Miniature CG models look like cheap plastic when materials lack crevice depth, bevel highlights, and tonal discipline. This guide documents the exact Cycles + AgX shading and lighting craft distilled from Project 001.

---

## 1. Color Management & 70 / 25 / 5 Discipline

- **View Transform**: `AgX`
- **Look**: `AgX - Punchy` (or `AgX - Medium High Contrast` for wider highlight roll-off)
- **Exposure**: `-0.25` to `+0.05` (tune in Lookdev Studio, never compensate with blown-out lights)
- **Color Budget**:
  - **70% Environment Base**: Deep nocturnal slate/indigo/obsidian (`Base Color` linear luminance `0.005–0.04`).
  - **25% Coherent Warm Practicals**: Candle-amber windows, warm gold VU bars, bronze rim reflections (`(1.0, 0.54–0.68, 0.12–0.24)`).
  - **5% Single Theme Accent**: One saturated accent color (e.g., cinnabar red lacquer + velvet cradle + VU peak bars `14..15`).

---

## 2. The 4-Layer Miniature PBR Shader Recipe

Every procedural non-emissive surface in `turntable_kit/primitives.py` (`add_ao_weather`) stacks four physical cues:

1. **Ambient Occlusion Crevice Darkening**:
   - `ShaderNodeAmbientOcclusion(samples=12, Distance=0.045..0.065)` → `Power(2.0)` → `Mix(MULTIPLY, Factor=0.65..0.78)`.
   - Grounds tiny trim joints, plinth feet, architectural eaves, and knurled rings so objects feel physically heavy.
2. **Tight Pointiness Edge Wear**:
   - `Geometry.Pointiness -> MapRange(From Min=0.545, From Max=0.60, To Max=0.06..0.22)` blended gently into `Base Color`.
   - **Critical rule**: Keep `From Min >= 0.545`! Lower thresholds (`0.50–0.52`) wash out flat surfaces into chalky grey.
3. **Micro-Roughness Breakup**:
   - `TexNoise(Scale=42, Detail=6)` mapped to `[rough_val - 0.10, rough_val + 0.14]` breaks up uniform CG specular highlights.
4. **Cycles Shader Bevel**:
   - `ShaderNodeBevel(samples=4, Radius=0.0007..0.0022)` layered on top of procedural bump normals catches razor-thin moonlight rim highlights on every miniature edge without subdividing meshes to millions of polygons.

---

## 3. Physical Anisotropic Micro-Groove Vinyl Shader

Real vinyl records show two rotating light fans ("hourglass" speculars) plus subtle matte/gloss concentric track bands separated by smooth silent gaps. `build_hardware_materials()` recreates this 100% procedurally:

- **Radial Distance Mask**: Compute `r = length(Object.xy)`. Restrict grooves strictly to `r = 0.355 .. 0.968` so the center label and outer lead-in rim stay mirror-smooth.
- **Acoustic Track Bands**: Feed `(r, r, 0)` into 1D `TexNoise(Scale=38)` to vary base darkness (`0.0042..0.0110`) and groove roughness (`0.13..0.25`) across concentric song tracks.
- **Silent Inter-Track Gaps**: `TexWave(RINGS, Z, Scale=14)` thresholded via `MapRange(0.06..0.16)` creates glossy smooth dividing bands (`Roughness = 0.065`, `Anisotropic = 0`).
- **Dual-Fan Anisotropy**: Set `ShaderNodeTangent(RADIAL, Z)` into `Principled.Tangent`, drive `Anisotropic = 0.84 * groove_amp`, and add `Coat Weight = 0.58, Coat Roughness = 0.045`.
- **Micro-Groove Bump**: `TexWave(RINGS, Z, Scale=340, Distortion=0)` × `groove_amp` → `Bump(Strength=0.24, Distance=0.00045)`.

---

## 4. Warm Emissives That Stay Rich Under AgX

Under AgX, cranking a pale-yellow emission to strength `20` desaturates straight to flat white. Instead:
- **Title Plaque Gold Leaf**: Use deep warm gold `Base Color = (0.96, 0.68, 0.22)`, `Metallic = 0.55`, plus subtle self-illumination `Emission Color = (1.0, 0.54, 0.10)` at `Strength = 0.55`. Pair against matte charcoal plaque backing (`Base Color = (0.004, 0.005, 0.008)`, `Roughness = 0.68`, `Specular = 0.15`) so text pops cleanly in dark renders.
- **VU LED Bars**: Drive both `Base Color` (smoked amber/ruby glass when off → saturated gold/crimson when on) AND `Emission Strength` (`0.0 -> 4.8` gold, `0.0 -> 5.5` peak red) from `ObjectInfo.Color.R`.
- **Dramatic Beat Flashes**: Place a tight-cone `SPOT` light aimed directly at the focal action (e.g., bridge centerpiece or impact point) for 10–14 frames rather than boosting a wide `AREA` key light, keeping the surrounding dark walnut desk rich and un-washed.

---

## 5. Dual-Light Lookdev Studio QA Checklist

Run `assets/templates/turntable_kit/lookdev_studio.py --target all` before full scene assembly and inspect all 4 outputs visually:

1. `lookdev_materials_neutral.png`: Confirm clear value & roughness separation across lacquer, rosewood, cast bronze, brushed bronze, gold, slate, crimson, jade, and vinyl.
2. `lookdev_turntable_neutral.png`: Audit geometry silhouettes, well clearance, strobe dots, corner control spacing, and zero inverted normals.
3. `lookdev_turntable_night.png`: Confirm strong moonlight blue-silver rim catchlights against warm front-fill readability on plaque and VU bars.
4. `lookdev_turntable_macro_vu.png`: Verify crisp 3D font bevels, smoked glass appearance of unlit VU slots, and smooth bevels on knobs/faders.
