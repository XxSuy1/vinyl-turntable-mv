# Modular 3-Layer Asset Library (`v3.0`)

Build **288 original, zero-external-texture 3D vinyl turntable worlds** (`8 Turntables × 6 Stages × 6 Backdrops`) in Blender 5.3 (Cycles + AgX) across **3 one-flag visual styles** (`pbr`, `arcane`, `cel`) and **4 lighting moods** (`warm_gold`, `cyber_cold`, `crimson_noir`, `jade_dawn`) using a single locked spatial contract.

Every asset module under `assets/templates/modular_3layer/` is 100% procedural Python (`bpy` + `bmesh`), ships with zero external images, zero portraits, and zero copyrighted names, and composes cleanly through [compose_3layer_scene.py](../scripts/compose_3layer_scene.py).

---

## 1. Locked 3-Layer Spatial & Camera Contract

All three layers share the metric Blender coordinate system (`1 BU = 1.0 m`, Z-up, camera looking along `+Y` from `-Y`):

| Layer | Module | Coordinate Envelope | Design Rules |
| :--- | :--- | :--- | :--- |
| **Layer 1 · Turntable** | [turntable_pack.py](../assets/templates/modular_3layer/turntable_pack.py) | Footprint `\|X\| <= 0.26 m`, `\|Y\| <= 0.22 m`, `Z ∈ [0.00, 0.10] m`<br>12" vinyl top **`Z = +0.098 m`**, **`R = 0.150 m`** | Centered at `(0, 0, 0)`; multi-part beveled chassis, tonearm, sculptural theme props, and anti-washout ASCII front plaque (`Base Color 0.008`, `Roughness 0.72`, `Specular 0.02`). |
| **Layer 2 · Stage** | [stage_pack.py](../assets/templates/modular_3layer/stage_pack.py) | Center socket **`\|X\| <= 0.275 m, \|Y\| <= 0.235 m`** kept clear above `Z = 0.0`<br>Side wings `\|X\| ∈ [0.29, 0.72] m`, front apron `Y ∈ [-0.42, -0.25] m`, rear cliff **`Y <= +0.42 m`** | Flat support pad at `Z <= 0.0` accepts any of the 8 turntables with zero clipping; never protrudes past `Y = +0.44 m` into the backdrop depth zone. |
| **Layer 3 · Backdrop** | [backdrop_pack.py](../assets/templates/modular_3layer/backdrop_pack.py) | Strictly behind stage cliff at **`Y >= +0.58 m`** | Low-saturation atmospheric silhouette architecture, volumetric glow cards, and sky cyclorama scaled for the locked hero camera's upper half-frame. |

### Locked `#27` Hero Camera (`setup_locked_camera`)

Defined in [stylized_kit.py](../assets/templates/modular_3layer/stylized_kit.py):

- **`hero` (default)**: `location = (-0.025, -0.82, 0.58)`, `rotation_euler = (63°, 0°, -0.5°)`, `lens = 35 mm`, `sensor_width = 36 mm`, `f/3.6` depth of field focused on the turntable centerpiece.
- **`turntable_closeup`**: Tight studio macro angle framing the turntable plinth, platter grooves, sculptural mechanisms, and front plaque.
- **`wide_stage`**: Pulled-back establishing view emphasizing the full foreground stage envelope and distant backdrop horizon.

---

## 2. Complete Modular Catalog (`8 × 6 × 6 = 288` Combinations)

### 2.1 Layer 1 — 8 Original Sculptural Turntables (`TURNTABLE_CATALOG`)

| Key | Archetype & Silhouette | Plaque Legend | Signature Procedural Details |
| :--- | :--- | :--- | :--- |
| `orbital_engine` | Sci-Fi 7-Buttress Planetary Engine Deck | `ORBITAL DECK 01 / LP 33` | Seven radial structural buttresses, plasma core rim, industrial armor plates |
| `brass_orrery` | Steampunk Brass Star-Rail Orrery Deck | `STAR RAIL 33 / ORRERY` | Nested celestial brass rings, geared astrolabe arms, warm vacuum indicator |
| `cryo_chess` | Tactical Cryo Chessboard Deck | `CRYO GAMBIT / -196C` | Checkered cryo plinth, frost condenser tubes, `-196C` analog pressure gauge |
| `tramway_1987` | Retro 1987 Brass-Gate Tramway Deck | `TRAMWAY 1987 / LP 33` | Riveted transit trim, collapsible brass accordion gate, twin amber signal lamps |
| `clockwork_reliquary` | Gothic Brass Clockwork & Vacuum-Tube Deck | `CLOCKWORK / LP 33` | Exposed escapement gears, glowing triode glass tubes, chamfered filigree bezel |
| `porcelain_pavilion` | Blue-and-White Porcelain & Jade Scroll Deck | `PORCELAIN / LP 33` | Glazed porcelain body, jade scroll rollers, upturned miniature pavilion cornice |
| `grand_opera` | Crimson Velvet & Gold Arch Opera Deck | `GRAND OPERA / LP 33` | Sculpted gilt proscenium arch, velvet-lined plinth recess, twin brass footlights |
| `cathedral_organ` | Golden Pipe-Organ & Kintsugi Vinyl Deck | `PIPE ORGAN / LP 33` | Stepped brass organ pipe ranks, rose-window medallion, molten gold inlay seams |

### 2.2 Layer 2 — 6 Modular Foreground Stages (`STAGE_CATALOG`)

| Key | Foreground World | Key Props & Spatial Framing |
| :--- | :--- | :--- |
| `polar_mining_pit` | Sub-zero industrial steel excavation deck | Hazard stripes, miniature ore transport truck, overhead gantry crane, telemetry console |
| `rain_tram_alley` | Wet nocturnal cobblestone tramway | Sunken twin steel rails, glowing vintage streetlamp, retro storefront canopy, puddle reflections |
| `obsidian_altar` | Cracked dark-stone sanctuary dais | Glowing molten kintsugi gold fissures, brass candle stands, chamfered gothic steps |
| `lotus_mirror_pier` | Dark mirror-water pavilion pier | Carved timber railings, twin stone lanterns, glossy black water plane, floating crimson petals |
| `opera_velvet_stage` | Curved mahogany theater apron | Plush crimson velvet side drapes, warm brass footlights, antique porcelain teacup prop |
| `mariner_trunk_desk` | Vintage brass-riveted steamer trunk desk | Unfurled parchment sea-chart, brass compass, telescoping spyglass, open pocket watch |

### 2.3 Layer 3 — 6 Atmospheric Backdrop Worlds (`BACKDROP_CATALOG`)

| Key | Distant World | Atmospheric Depth Elements |
| :--- | :--- | :--- |
| `frozen_megacity` | Ice-shrouded ruined megacity skyline | Twin colossal blue plasma thruster pillars, snow-mantled towers, orbital ring horizon glow |
| `neon_rain_canyon` | Rain-veiled vertical city canyon | Layered tenement silhouettes, amber & cyan geometric light-boxes, bokeh depth towers |
| `gothic_rose_cathedral` | Soaring nocturnal cathedral nave | Pointed gothic arches, backlit stained-glass rose medallion, misty stone colonnade |
| `moonlit_ink_pavilion` | Layered ink-wash mountain sanctuary | Stacked silhouette peaks, upturned pavilion eaves, drifting cloud ribbons, warm lattice windows |
| `sunset_lighthouse_bay` | Twilight coastal cliff headland | Amber-violet sunset cyclorama, sweeping lighthouse beacon beam, drifting cream paper balloons |
| `lantern_cloud_sea` | Twilight cloud sea & lantern ascent | Rolling indigo cloud layers, rising constellation of warm golden sky lanterns |

---

## 3. Three Rendering Styles & Four Lighting Moods

Configured automatically via `setup_render(scene, style=...)` and `setup_3layer_lighting(scene, mood=..., style=...)` in [stylized_kit.py](../assets/templates/modular_3layer/stylized_kit.py):

### Rendering Styles (`--style`)

| Style | Shader Helper | Compositor & Ink Stack | Best For |
| :--- | :--- | :--- | :--- |
| **`pbr`** | `make_pbr_mat` | Cycles `AgX - Medium High Contrast` + `Fog Glow` only (**zero Freestyle**) | Hard-surface sci-fi, photoreal lacquer, brushed brass, glossy wet reflections (`orbital_engine`, `cryo_chess`) |
| **`arcane`** | `make_impasto_mat` (procedural 3-pass painterly brushstroke normal/albedo breakup) | Cycles `AgX` + Blender 5.3 **Anisotropic Kuwahara** + `Fog Glow` + subtle Freestyle charcoal lines (backdrop excluded) | Hand-painted storybook & graphic-novel 2D-on-3D cinema (`brass_orrery`, `mariner_trunk_desk`, `cathedral_organ`) |
| **`cel`** | `make_cel_mat` (Cycles-native `Normal · KeyDir` soft-stepped ColorRamp + Fresnel rim, **zero `ShaderToRGB`**) | Cycles `AgX` + crisp directional Rim + `Fog Glow` (**zero Freestyle CPU overhead**) | High-speed anime-style graphic clarity with full GPU OptiX scaling (`porcelain_pavilion`, `neon_rain_canyon`) |

> **Linux / Headless Safeguard**: `setup_render()` enforces `scene.render.compositor_device = "CPU"` (preventing headless EGL/OpenGL compositor crashes on cloud Linux GPUs) and selects `OPTIX` -> `CUDA` -> `CPU` with `OPENIMAGEDENOISE` automatically.

### Lighting Moods (`--mood`)

- **`warm_gold`**: Warm tungsten key, deep indigo shadow fill, molten amber rim — classic theatrical warmth.
- **`cyber_cold`**: Crisp ice-cyan rim, deep slate shadows, surgical white key — sci-fi & cryo industrial contrast.
- **`crimson_noir`**: Velvet ruby accents, moody chiaroscuro key, warm gold specular edge — opera & gothic drama.
- **`jade_dawn`**: Celadon-teal atmospheric bounce paired with soft apricot sunrise key — tranquil coastal & porcelain scenes.

`setup_3layer_lighting()` applies **Blender 5.3 Cycles Light Linking** (when supported) so the hero turntable receives `100%` focused key/rim clarity while the foreground stage and distant backdrop step down smoothly in visual hierarchy.

---

## 4. CLI Cookbook (`compose_3layer_scene.py` & Standalone Packs)

### List All 288 Modular Combinations

```bash
blender -b --python skills/vinyl-turntable-mv/scripts/compose_3layer_scene.py -- --list
```

### Compose & Render Any Custom 3-Layer World

```bash
# Flagship painterly steampunk coastal diorama
blender -b --python skills/vinyl-turntable-mv/scripts/compose_3layer_scene.py -- \
  --turntable brass_orrery \
  --stage mariner_trunk_desk \
  --backdrop sunset_lighthouse_bay \
  --style arcane --mood warm_gold \
  --width 1920 --height 1080 --samples 64 \
  --out ./out/orrery_harbor.blend \
  --render ./out/orrery_harbor.png

# Hard-surface sci-fi orbital mining scene
blender -b --python skills/vinyl-turntable-mv/scripts/compose_3layer_scene.py -- \
  --turntable orbital_engine \
  --stage polar_mining_pit \
  --backdrop frozen_megacity \
  --style pbr --mood cyber_cold \
  --width 2560 --height 1440 --samples 64 \
  --out ./out/orbital_pit.blend \
  --render ./out/orbital_pit_2k.png

# GPU-native Cel-shaded ink pavilion scene (zero Freestyle bottleneck)
blender -b --python skills/vinyl-turntable-mv/scripts/compose_3layer_scene.py -- \
  --turntable porcelain_pavilion \
  --stage lotus_mirror_pier \
  --backdrop moonlit_ink_pavilion \
  --style cel --mood jade_dawn \
  --width 1920 --height 1080 --samples 48 \
  --out ./out/porcelain_lotus.blend \
  --render ./out/porcelain_lotus.png
```

### Build Single Layers Standalone (Fast Asset Lookdev)

```bash
# Inspect any single turntable in isolation
blender -b --python skills/vinyl-turntable-mv/assets/templates/modular_3layer/turntable_pack.py -- \
  --theme cathedral_organ --style arcane --out ./cathedral_organ.blend --render ./cathedral_organ.png

# Inspect any single stage plane
blender -b --python skills/vinyl-turntable-mv/assets/templates/modular_3layer/stage_pack.py -- \
  --theme obsidian_altar --style arcane --out ./obsidian_altar.blend --render ./obsidian_altar.png

# Inspect any single backdrop world
blender -b --python skills/vinyl-turntable-mv/assets/templates/modular_3layer/backdrop_pack.py -- \
  --theme lantern_cloud_sea --style arcane --out ./lantern_cloud_sea.blend --render ./lantern_cloud_sea.png
```

### Curated 3-Layer Pairing Presets

| Aesthetic Direction | `--turntable` | `--stage` | `--backdrop` | `--style` | `--mood` |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Storybook Maritime Orrery** | `brass_orrery` | `mariner_trunk_desk` | `sunset_lighthouse_bay` | `arcane` | `warm_gold` |
| **Cryo Megastructure** | `orbital_engine` | `polar_mining_pit` | `frozen_megacity` | `pbr` | `cyber_cold` |
| **Nocturnal Rain Transit** | `tramway_1987` | `rain_tram_alley` | `neon_rain_canyon` | `arcane` | `cyber_cold` |
| **Kintsugi Cathedral Organ** | `cathedral_organ` | `obsidian_altar` | `gothic_rose_cathedral` | `arcane` | `warm_gold` |
| **Moonlit Porcelain Pier** | `porcelain_pavilion` | `lotus_mirror_pier` | `moonlit_ink_pavilion` | `cel` | `jade_dawn` |
| **Velvet Grand Opera** | `grand_opera` | `opera_velvet_stage` | `lantern_cloud_sea` | `arcane` | `crimson_noir` |

---

## 5. Extending the Library Safely

When authoring new turntables, stages, or backdrops:
1. Keep **zero external file dependencies** — use `make_pbr_mat`, `make_impasto_mat`, `make_cel_mat`, and `make_anti_washout_plaque` from `stylized_kit.py`.
2. Respect the exact clearance bounds (`|X|<=0.26, |Y|<=0.22` for turntables; `|X|<=0.275, |Y|<=0.235` socket clear & `Y<=0.42` rear cliff for stages; `Y>=0.58` for backdrops).
3. Use pure ASCII typography on procedural plaques (`LP 33`, `33 RPM`, `-196C`) — avoid Unicode fractions or rare glyphs that fallback inconsistently across OS fonts.
4. Keep every scene ready for cloud micro-batch rendering (`unpacked=0`, `compositor_device="CPU"`, and `use_persistent_data=False` whenever animated scenes swap act collections across frames).
