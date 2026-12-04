---
name: vinyl-turntable-mv
description: >-
  End-to-end procedural Blender 5.x (4.x compatible) pipeline and modular 3-layer
  asset library for building seamless-loop miniature vinyl turntable music videos:
  v3.0 zero-texture modular asset packs (8 sculptural turntables x 6 foreground
  stages x 6 atmospheric backdrops = 288 mix-and-match worlds across pbr, arcane
  painterly 2D-on-3D, and GPU-native cel styles via compose_3layer_scene.py),
  audio beat/downbeat, 3-band energy and per-character vocal onset extraction,
  parametric hardware turntable & 1980s retro grand cinema marquee modeling
  (plinth, recessed well, anisotropic micro-groove vinyl, gimbal tonearm with
  exact stylus IK, 16-bar WAV-driven VU meter, anti-washout backlit signbox),
  8-camera multi-act transforming stages with native C++ 3D-noise dissolves and
  3-band beat-reactive lighting, dual-light Lookdev Studio QA, cross-platform
  cloud .blend packing, serialized micro-batch cloud GPU render farming,
  synced-subtitle BT.709 FFmpeg mastering, and 4:3/3:4 social cover generation.
  Use when the user asks to create a 3D vinyl record player or turntable diorama,
  mix and match modular turntable/stage/backdrop worlds, turn a song/WAV into a
  Blender miniature turntable MV, build multi-camera beat-reactive music stages,
  or package, cloud-render, and master Blender Cycles music animations.
---

# Vinyl Turntable MV (`vinyl-turntable-mv`)

Build broadcast-grade, single-take, seamless-loop **miniature vinyl turntable music videos** in procedural Blender Python (`bpy` + `bmesh` + Cycles + AgX) for **any song and visual theme** — now featuring the **v3.0 Modular 3-Layer Asset Library (`8 Turntables × 6 Stages × 6 Backdrops = 288` zero-texture combinations across `pbr`, `arcane`, and `cel` styles)**.

> **Pipeline at a glance:**
> `0. Audio & Spatial Contracts` → `1. Modular 3-Layer Selection or Blocking` → `2. Turntable, Stage & Backdrop Build` → `3. Dual-Light Lookdev Studio QA` → `4. Decoupled Choreography & VU Baking` → `5. Versioned Cloud Packaging` → `6. 3-Frame Probe, Batch OptiX Render & BT.709 Mux`

---

## Progressive Disclosure Map

Load only the reference file required for your current stage:

| Stage / Topic | Reference |
| :--- | :--- |
| **v3.0 Modular 3-Layer Asset Library**: `1 BU = 1 m` spatial contract (`R=0.15m`, `Z=0.098m`, `Y<=0.42m`, `Y>=0.58m`, `#27` 35mm camera), 8 Turntables × 6 Stages × 6 Backdrops (288 combinations), `pbr / arcane / cel` styles & `compose_3layer_scene.py` CLI cookbook | [Modular 3-Layer Asset Library](references/modular_3layer_assets.md) |
| Turntable dimensions, radial clearance envelope, micro-groove vinyl shader, gimbal stylus IK, theme reskinning | [Coordinate & Hardware Spec](references/coordinate-and-hardware-spec.md) |
| Decoupled stage/hero animation, Blender 5.x Layered Actions, 3s tonearm drop ritual, VU ballistics, pixel-exact loop closure | [Stage & Animation Playbook](references/stage-and-animation-playbook.md) |
| Cycles AgX calibration, 70/25/5 color discipline, AO + Pointiness + Bevel PBR craft, Lookdev Studio dual-light QA | [Lookdev & Materials Guide](references/lookdev-and-materials.md) |
| Non-destructive `.blend` milestones, Linux cloud packing, 3-frame probe, OptiX + OIDN GPU batching, FFmpeg BT.709 verification | [Render & Delivery Pipeline](references/render-and-delivery-pipeline.md) |
| **Cinema Edition v2**: 8-camera `timeline_markers` zero-smear cuts, 3-band beat-reactive lighting, anti-washout signbox, 3D-noise dissolve, serialized Colab micro-batch farm & 4:3/3:4 social covers | [Cinema Multi-Cam & Cloud Farm](references/cinema-multicam-and-cloud-farm.md) |

### Bundled Runnable Tooling

- **v3.0 Modular 3-Layer Composer & Asset Packs (`scripts/` + `assets/templates/modular_3layer/`)**:
  - [compose_3layer_scene.py](scripts/compose_3layer_scene.py) — Mix-and-match CLI assembling any of the **288 combinations** (`--turntable`, `--stage`, `--backdrop`, `--style pbr|arcane|cel`, `--mood`, `--list`, `--out`, `--render`).
  - [modular_3layer/stylized_kit.py](assets/templates/modular_3layer/stylized_kit.py) — Shared procedural PBR, 3-pass painterly impasto (`arcane`), Cycles-native `Normal·KeyDir` hybrid cel (`cel`, zero `ShaderToRGB`), anti-washout ASCII plaques, locked `#27` camera, Cycles Light Linking, and Blender 5.3 CPU-safe compositor.
  - [modular_3layer/turntable_pack.py](assets/templates/modular_3layer/turntable_pack.py) — 8 original sculptural turntables (`orbital_engine`, `brass_orrery`, `cryo_chess`, `tramway_1987`, `clockwork_reliquary`, `porcelain_pavilion`, `grand_opera`, `cathedral_organ`).
  - [modular_3layer/stage_pack.py](assets/templates/modular_3layer/stage_pack.py) — 6 modular foreground stages with locked turntable socket clearance (`polar_mining_pit`, `rain_tram_alley`, `obsidian_altar`, `lotus_mirror_pier`, `opera_velvet_stage`, `mariner_trunk_desk`).
  - [modular_3layer/backdrop_pack.py](assets/templates/modular_3layer/backdrop_pack.py) — 6 distant atmospheric backdrop worlds (`frozen_megacity`, `neon_rain_canyon`, `gothic_rose_cathedral`, `moonlit_ink_pavilion`, `sunset_lighthouse_bay`, `lantern_cloud_sea`).
- **Audio & Timing CLI (`scripts/`)**:
  - [analyze_beats.py](scripts/analyze_beats.py) — NumPy/SciPy beat, BPM, 4-beat downbeat bar phase, and per-bar dB loudness extractor (`beats.json`).
  - [extract_3band_energy.py](scripts/extract_3band_energy.py) — 30 fps 3-band (`rms`, `bass`, `mid`, `vocal`, `high`, `onset_flux`) audio energy + beat extractor (`energy_30fps.json`, `beats.json`) with pure-stdlib fallback for beat-reactive lighting.
  - [align_char_onsets.py](scripts/align_char_onsets.py) — Stereo mid-side vocal isolation + spectral flux + DP character/word onset aligner (`char_onsets.json` + audible click-track check WAV).
  - [vu_meter_baker.py](scripts/vu_meter_baker.py) — **Zero-dependency** (Python stdlib only) dual-band WAV RMS + soft-knee compressor + ballistic VU analyzer & Blender 5.x/4.x F-curve baker.
- **Render, Cloud Farm & Delivery CLI (`scripts/`)**:
  - [pack_for_cloud.py](scripts/pack_for_cloud.py) — Packs textures/fonts, strips VSE sound strips, saves compressed `.blend` with audit JSON.
  - [render_batch_optix.py](scripts/render_batch_optix.py) — Resumable OptiX/CUDA/HIP/Metal/CPU batch renderer (`--probe` 3-frame mode, OIDN GPU, atomic writes, `--stop-file`).
  - [cloud_microbatch_farm.py](scripts/cloud_microbatch_farm.py) — Serialized `<= 120`-frame micro-batch cloud GPU farm orchestrator with overlapped downloads (`0s` idle), auto-requeue, `<= 2` GPU safety cap, and mandatory zero-billing teardown verification.
  - [mux_master_mp4.py](scripts/mux_master_mp4.py) — FFmpeg BT.709 H.264 + AAC 320k audio-aligned muxer with automatic `ffprobe` frame/duration check.
  - [master_with_subtitles.py](scripts/master_with_subtitles.py) — Full trio assembler (`clean_nosub` / `master` / `share`) with synced `.srt` -> `.ass` styling, smooth cosine ND scrim, loop `MAD/PSNR`, and 12-frame master verification contact sheet.
  - [make_social_covers.py](scripts/make_social_covers.py) — Lossless `4:3` (`1920x1440` framed & full-bleed), `3:4` (`1242x1656` giant artist+song grid layout), and `9:16` (`1080x1920`) social cover generator.
  - [export_promo_2k.py](scripts/export_promo_2k.py) — True-2K (`2560x1440`) progressive JPEG commercial promo exporter (`quality >= 80`).
  - [colab_render.sh](scripts/colab_render.sh) — Generic Linux cloud GPU wrapper (downloads Blender 5.3, renders via `render_batch_optix.py`, muxes MP4).
- **Classic v1 & Cinema v2 Templates (`assets/templates/`)**:
  - [turntable_kit/primitives.py](assets/templates/turntable_kit/primitives.py) — Pure-procedural `bmesh` primitives and AgX AO/Pointiness/Bevel PBR builders (zero external textures required).
  - [turntable_kit/turntable_hardware.py](assets/templates/turntable_kit/turntable_hardware.py) — Parameterized plinth, recessed well, 16-bar VU bay, collision-free corner controls, stepped platter rim (72 strobe dots), anisotropic vinyl disc, optional 8-sector outer stage ring, and IK gimbal tonearm.
  - [turntable_kit/anim_helpers.py](assets/templates/turntable_kit/anim_helpers.py) — Blender 5.x Layered Action / 4.x compatible `vis_step`, `pop_overshoot`, `animate_tonearm_loop`, `animate_platter_spin`, orbit camera, and moonlight rig.
  - [turntable_kit/lookdev_studio.py](assets/templates/turntable_kit/lookdev_studio.py) — Headless cyclorama QA studio (material calibration ball board + Night/Neutral turntable shots).
  - [turntable_kit/starter_scene.py](assets/templates/turntable_kit/starter_scene.py) — One-command Classic Edition starter `.blend` generator with animated tonearm drop, spinning vinyl, and real/demo VU bars.
  - [cinema_kit/cinema_audio_driver.py](assets/templates/cinema_kit/cinema_audio_driver.py) — 3-band beat envelopes, zero-smear `scene.timeline_markers` camera cut binder, and native C++ `AVERAGE` 3D-noise field dissolve injector.
  - [cinema_kit/cinema_turntable.py](assets/templates/cinema_kit/cinema_turntable.py) — Procedural 1980s retro grand cinema marquee arch turntable, 35mm dual-reel projector, anti-washout backlit signbox, and nocturnal harbor balcony backdrop.
  - [cinema_kit/retro_turntables_4styles.py](assets/templates/cinema_kit/retro_turntables_4styles.py) — 4 procedural 1980s sculptural turntable archetypes (`tonglau` / `cinema` / `ferry` / `boombox`) with `--render-showcase` 2x2 mode.
  - [cinema_kit/cinema_worlds_4scenes.py](assets/templates/cinema_kit/cinema_worlds_4scenes.py) — 4 complete 16:9 exterior worlds & matching miniature vinyl stages (`rainy_alley` / `darkroom` / `harbour` / `jazz`).
  - [cinema_kit/cinema_stage_jazz.py](assets/templates/cinema_kit/cinema_stage_jazz.py) — One-command **Cinema Edition v2** starter `.blend` + 2x2 showcase builder: 8 cameras, 3-act transforming miniature jazz ballroom, and 3-band beat-reactive lighting.
  - [project_layout/timeline_schema.json](assets/templates/project_layout/timeline_schema.json) — Example single-source-of-truth timeline contract.

---

## Fast Track: v3.0 Modular 3-Layer Composition

When the user wants rapid lookdev options or a mix-and-match themed world before building custom platter story animation, start with the **v3.0 Modular 3-Layer Library** (see [Modular 3-Layer Asset Library](references/modular_3layer_assets.md)):

```bash
# 1. Inspect all 8 turntables, 6 stages, and 6 backdrops (288 combinations)
blender -b --python skills/vinyl-turntable-mv/scripts/compose_3layer_scene.py -- --list

# 2. Compose & render a locked-camera 3-layer Cycles AgX scene in one command
blender -b --python skills/vinyl-turntable-mv/scripts/compose_3layer_scene.py -- \
  --turntable brass_orrery \
  --stage mariner_trunk_desk \
  --backdrop sunset_lighthouse_bay \
  --style arcane --mood warm_gold \
  --width 1920 --height 1080 --samples 64 \
  --out ./02_blender/01_modular_base.blend \
  --render ./02_blender/preview_3layer.png
```

Render 3–4 visual option stills first so the user picks the exact `(Turntable, Stage, Backdrop, Style)` visually before investing time in full-length animation.

---

## Core 7-Step Production Workflow

### Step 0: Lock Audio, Spatial & Color Contracts First
Never write geometry before locking three invariants:
1. **Audio & frame contract**: Run [analyze_beats.py](scripts/analyze_beats.py) (and [align_char_onsets.py](scripts/align_char_onsets.py) when lyrics drive cues). Standardize frame math across every script:
   ```python
   frame = round(seconds * fps) + 1  # frame 1 == 0.000s
   ```
   Reserve **~3.0 s** at the start for an unhurried tonearm lift-sweep-drop ritual (e.g., 90 frames @ 30 fps) and **~1.5 s** at the tail for retract-to-empty-vinyl + arm return so `frame_start` and `frame_end` form a pixel-exact loop.
2. **Spatial envelope contract**:
   - **v3.0 Modular 3-Layer Contract (`1 BU = 1.0 m`)**: Turntable within `|X| <= 0.26, |Y| <= 0.22, Z ∈ [0, 0.10]`, vinyl top `Z = +0.098, R = 0.150`; Stage socket clear `|X| <= 0.275, |Y| <= 0.235`, rear cliff `Y <= +0.42`; Backdrop strictly `Y >= +0.58`. See [Modular 3-Layer Asset Library](references/modular_3layer_assets.md).
   - **v1 Classic Hardware Contract**: Vinyl top surface strictly at `Z0 = 0.000`, `r_vinyl = 1.000`, deck at `z = -0.050`, desk floor at `z = -0.470`, outer stage ring at `r = 0.970..1.300`, stylus landing at `r = 1.318`, and all corner controls strictly at `sqrt(x^2 + y^2) > 1.38`. See [Coordinate & Hardware Spec](references/coordinate-and-hardware-spec.md).
3. **70 / 25 / 5 color discipline**: Lock `70%` deep low-value nocturnal/environment base + `25%` coherent warm practical lights + `5%` single theme accent hue. Forbid modules from introducing arbitrary neon hues.

### Step 1: Blocking & Camera Lock
1. Bootstrap a working turntable `.blend` immediately with [compose_3layer_scene.py](scripts/compose_3layer_scene.py) (v3.0 modular) or [starter_scene.py](assets/templates/turntable_kit/starter_scene.py) (v1 classic):
   ```bash
   blender -b --python skills/vinyl-turntable-mv/assets/templates/turntable_kit/starter_scene.py -- \
     --out ./02_blender/01_blocking.blend --title "SONG TITLE" --watermark "STUDIO" \
     --frames 300 --fps 30 --wav ./01_audio_refs/song.wav
   ```
2. Place low-poly proxy volumes for hero landmarks and characters on the platter mount plane to verify proportions and sightlines.
3. **Decouple camera focal length**: Keyframe ONLY `cam.location`, `cam.rotation_euler`, and `cam.data.dof.focus_distance`. Leave `cam.data.lens` unkeyframed so you can A/B compare focal lengths (e.g., 35mm vs 42mm vs 50mm) without rewriting animation curves.
4. Check sightline corridors from the active camera early — relocate foreground trees, pillars, or banners that block protagonists or the front VU bay / plaque.

### Step 2: Modular Asset Build + Idempotent Rebuild
Split the scene into clean reusable layers rather than one monolithic script:
- **Hardware / Turntable layer (reusable)**: `modular_3layer/turntable_pack.py` or `turntable_hardware.py`.
- **Foreground Stage layer**: `modular_3layer/stage_pack.py` or per-song platter terrain sitting cleanly inside the clearance envelope.
- **Backdrop world layer**: `modular_3layer/backdrop_pack.py` behind the rear cliff (`Y >= +0.58 m`), excluded from Freestyle ink (`FS_EXCLUDE`).
- **Heroes & platter story props**: Articulated characters and focal objects on the platter mount.

Enforce **three engineering rules**:
1. **Dedicated prefix + Collection** per module (e.g., `TT_`, `STG_`, `BG_`, `HERO_`).
2. **Idempotent rebuild**: Before rebuilding, each module cleans up ONLY its own prefix/collection objects (never touching `Lookdev_Studio` or unrelated layers).
3. **3-tier miniature detail**: Macro silhouette → Mid-scale structure (eaves, railings, armor plates, knurled dials) → Micro bevels & thickness (`Bevel` modifier + Cycles `ShaderNodeBevel`). Isolate glowing windows/LEDs into dedicated material slots.

### Step 3: Dual-Light Lookdev Studio QA
Before wiring complex animation, inspect materials and hero models in isolation using [lookdev_studio.py](assets/templates/turntable_kit/lookdev_studio.py):
```bash
blender -b --python skills/vinyl-turntable-mv/assets/templates/turntable_kit/lookdev_studio.py -- \
  --target all --out ./02_blender/lookdev_qa --samples 48
```
- Verify **Neutral studio light** first (silhouette, proportions, normal orientation, roughness separation, AO crevices).
- Verify **Night moonlight rig** second (cold blue-silver rim catchlights vs warm amber practicals, zero AgX white-clipping on plaques/lanterns, legible front VU bay).
- Use narrow-beam `SPOT` lights for localized flashes or dramatic accents; never flood the dark desk with wide area blasts.

### Step 4: Decoupled Animation & Real WAV VU Baking
1. **Static geometry + semantic Empty pivots**: Geometry builders output clean rest poses only. Attach every moving part to semantic Empty pivots (e.g., `Arm_Yaw` for Z-rotation, `Arm_Lift` for Y-pitch; separate `LeftArm`, `RightArm`, `Cape`, `Weapon` pivots for characters) to prevent scale distortion and gimbal lock.
2. **Separate stage & hero animation passes**: Drive elastic pop-ups with `pop_overshoot` (recursive `CONSTANT` visibility prevents ghost shadows), spin the vinyl an exact integer number of revolutions, and bake real audio energy into the 16 front VU bars using [vu_meter_baker.py](scripts/vu_meter_baker.py) (`lead_in_zero_until` + `fade_out_start` keep the loop endpoints cleanly dark).
3. **Contact-sheet pre-flight**: Render a diagnostic strip covering `[first frame, needle drop, opening hook, mid build, climax peak, last frame]` and visually verify zero clipping, zero occlusion, and `frame_start == frame_end`.

### Step 5: Non-Destructive Archiving & Cloud Packaging
1. Save incremental milestone `.blend` files (`01_blocking.blend` → `02_lookdev.blend` → `03_anim_full.blend` → `04_cloud.blend`); never overwrite earlier milestones.
2. Package for headless/Linux rendering via [pack_for_cloud.py](scripts/pack_for_cloud.py):
   ```bash
   blender -b ./02_blender/03_anim_full.blend --python skills/vinyl-turntable-mv/scripts/pack_for_cloud.py -- \
     --out ./02_blender/04_cloud.blend --report ./02_blender/pack_report.json
   ```
   Confirm `missing_images == []`, `unpacked_fonts == []`, and `removed_vse_sound_strips >= 0`.

### Step 6: 3-Frame Probe → Resumable OptiX Render → BT.709 Master Mux
1. **3-frame probe first** (start, mid, end) to confirm GPU OptiX acceleration, OIDN GPU denoising, fonts, and exposure match lookdev:
   ```bash
   blender -b ./02_blender/04_cloud.blend --python skills/vinyl-turntable-mv/scripts/render_batch_optix.py -- \
     --start 1 --end 300 --out ./02_blender/probe --samples 96 --res 1920x1080 --probe
   ```
2. **Full or split-machine batch render**: Run `render_batch_optix.py` locally and/or on cloud GPUs via [colab_render.sh](scripts/colab_render.sh). If splitting across two machines, inspect adjacent seam frames side-by-side before muxing.
3. **Deterministic master mux & verify**:
   ```bash
   python skills/vinyl-turntable-mv/scripts/mux_master_mp4.py \
     --frames ./02_blender/frames --start 1 --end 300 --fps 30 \
     --audio ./01_audio_refs/song.wav --out ./03_deliverables/master_1080p30.mp4 --crf 12
   ```

---

## Blender 5.x Critical Gotchas

- **Layered Actions API**: Never assume `action.fcurves` exists directly — traverse `action.layers -> strips -> channelbags -> fcurves` with fallback to `action.fcurves` (implemented in `anim_helpers.iter_fcurves`, `cinema_audio_driver`, and `vu_meter_baker.py`).
- **Blender 5.3 Compositor Glare & Headless CPU Compositor**: `CompositorNodeGlare.glare_type` and `.quality` moved to input sockets (`inputs["Type"].default_value = "Fog Glow"`, `NodeGroupOutput`). Set `scene.render.compositor_device = "CPU"` on headless Linux containers to avoid EGL/OpenGL crashes with Anisotropic Kuwahara or Fog Glow.
- **No `ShaderToRGB` in Cycles**: For cel/toon shading in Cycles (`--style cel`), compute `dot(Geometry.Normal, KeyDir)` -> `ColorRamp` + `LayerWeight` Fresnel rim (`stylized_kit.make_cel_mat`) instead of EEVEE-only `ShaderToRGB`.
- **Offline Destructive Edits & Motion Blur Cuts**: Run object deletions offline via `blender -b` (avoid live MCP `objects.remove` crashes), and use separate camera objects bound via `scene.timeline_markers` so Cycles Motion Blur never smears cut frames.
- **Persistent Data path & Act-Swapping**: Set `scene.render.use_persistent_data = True` (NOT `scene.cycles.use_persistent_data`) for static single-stage loops, and explicitly **`False`** for multi-act scenes that swap visibility/Freestyle geometry across frames to avoid BVH ghosting.
- **Linux headless denoiser**: Use `OPENIMAGEDENOISE` with `scene.cycles.denoising_use_gpu = True` on Linux containers to prevent missing `nvoptix.bin` failures.
- **Transparent dissolve blackness**: If using layered `Transparent BSDF` dissolves or fire rings, set `scene.cycles.transparent_max_bounces >= 24`.
- **FFmpeg 7/8/9+**: Use `-fps_mode passthrough` instead of deprecated `-vsync 0`, and apply `scale=out_color_matrix=bt709` before `yuv420p` when encoding from RGB PNGs.

## Non-Negotiable Quality Gates

Every delivered turntable MV must satisfy all five gates:
1. **Mechanical Honesty**: Feet rest cleanly on the support plane, platter sits inside a real recessed well or locked modular socket, controls clear the spinning rim, and the sapphire stylus lands cleanly on the vinyl groove.
2. **Audio-Locked Dynamics**: Beats, vocal cues, and VU bars / reactive lights reflect real WAV amplitude with attack/decay/peak-hold ballistics — never random sine wobble when audio exists.
3. **Pixel-Exact Seamless Loop**: `frame_start` and `frame_end` match on tonearm rest pose, empty vinyl angle (integer revolutions), zeroed VU bars, camera transform, and lighting energies.
4. **AgX Material Restraint**: Deep blacks stay rich (not washed-out grey), anti-washout plaques and warm practicals glow without clipping to flat white, and micro-grooves exhibit dual-fan radial anisotropic reflections.
5. **Verified Delivery**: Zero missing/corrupt PNG frames, zero seam color shift across machines, exact frame count & `<= 5 ms` A/V drift verified by `ffprobe`.
