# vinyl-turntable-mv

[![Agent Skills](https://img.shields.io/badge/Agent_Skills-Compatible-2ea44f?style=flat-square)](https://agentskills.io)
[![Blender](https://img.shields.io/badge/Blender-5.3%20%7C%204.x-EA7600?style=flat-square&logo=blender&logoColor=white)](https://www.blender.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg?style=flat-square)](LICENSE)

**English** | [简体中文](README.zh-CN.md)

An open-source [Agent Skill](https://agentskills.io) and procedural Blender Python toolkit for building **seamless-loop miniature vinyl turntable music videos** — now upgraded to **v2.0 (Cinema Multi-Cam Edition)** combining two shipped Cycles OptiX productions: the classic walnut-and-brass turntable (68 s / 2,040 frames) and the **8-camera 1980s retro grand cinema marquee series** (100 s / 3,000 frames @ true 2K30, 3-act transforming stages & 3-band beat-reactive lighting).

Give your coding agent a song (`.wav`), lyrics, and a visual theme; it brings the complete engineering playbook, zero-dependency procedural turntable & grand cinema hardware, 8-camera `timeline_markers` zero-smear cinematography, native C++ `AVERAGE` 3D-noise field dissolves, 3-band beat-reactive lighting, real WAV-driven 16-bar VU meter ballistics, dual-light Lookdev QA studio, serialized micro-batch cloud GPU farm orchestration, synced-subtitle FFmpeg BT.709 mastering, and `4:3` / `3:4` social cover tooling.

![Cinema Edition v2.0 True-2K Flagship Hero — Descending Crystal Chandelier Waltz & 35mm Dual-Reel Turntable (2560x1440 Cycles OptiX + AgX)](assets/showcase/cinema_hero_2k.jpg)

> *Above (**True-2K Flagship Hero · `2560×1440` Cycles OptiX + AgX**): Descending double-tier crystal chandelier, waltzing silhouettes, rose-gold tango ribbons, 35mm dual-reel cinema projector, and marquee lighting — rendered at native 2K with 100% procedural Art Deco signage and exported via `export_promo_2k.py` as a lightweight commercial progressive JPEG.*

![Cinema Edition v2.0 4-Camera Showcase — Master Veranda Anchor, Unfolding Begonia Doors & Grand Piano, Descending Crystal Chandelier Waltz & Elevated 54° Ballroom Crane](assets/showcase/cinema_edition_2x2.jpg)

> *Above (**v2.0 8-Camera Director's Cut · `2560×1440` 2×2**): Cycles OptiX + AgX multi-camera showcase (master marquee turntable loop anchor → unfolding begonia bi-fold doors & grand piano → descending crystal chandelier waltz → elevated 54° ballroom crane) — zero portraits, zero copyrighted textures.*

![4 Sculptural Retro Turntable Archetypes — Corner Old Tong Lau, Grand Cinema Marquee, Harbour Star Ferry & Asymmetric Neon Boombox](assets/showcase/turntables_4styles_2x2.jpg)

> *Above (**4 Sculptural Retro Turntable Archetypes · `2560×1440` 2×2**): Corner Curved Tong Lau tenement, Grand Cinema marquee arch, Victoria Harbour Star Ferry hull, and Asymmetric Neon Boombox stack — Cycles OptiX studio renders with procedural Art Deco signage.*

![4 Complete 16:9 Exterior Worlds & Miniature Vinyl Stages — Rainy Alley VIP Box, Silver-Halide Darkroom, Harbour Fireworks Veranda & Midnight Velvet Jazz Salon](assets/showcase/worlds_4scenes_2x2.jpg)

> *Above (**4 Complete 16:9 Exterior Worlds & Stages · `2560×1440` 2×2**): Rainy Alley 1992 neon portal, Silver-Halide Darkroom mechanical iris, Harbour Fireworks veranda, and Midnight Velvet Jazz chandelier ballroom.*

![Procedural Lookdev Showcase — Night Hero, Macro VU & Controls, Neutral Geometry QA & 10-Material AgX Calibration Board](assets/showcase/hero_showcase_2x2.jpg)

> *Above (**v1 Classic Edition · `2560×1440` 2×2**): 100% procedural Cycles AgX renders generated directly by `lookdev_studio.py` (night moonlight hero → macro VU & fascia close-up → neutral geometry & vinyl micro-groove audit → 10-material PBR calibration board).*

---

## Install as an Agent Skill

```bash
npx skills add XxSuy1/vinyl-turntable-mv
```

Or copy `skills/vinyl-turntable-mv/` into your agent's skills directory (`.agents/skills/`, `.claude/skills/`, `~/.gemini/config/skills/`, etc.). Works with any agent supporting the [Agent Skills](https://agentskills.io) specification (Antigravity, Claude Code, Codex, Cursor, Gemini CLI, OpenCode).

### Example Prompts Once Installed

- *"Turn `song.wav` into a 60-second seamless-loop miniature vinyl turntable MV in Blender: late-night Tokyo jazz cafe inside the record, walnut & brass turntable, real WAV VU meter."*
- *"Build a procedural cyberpunk record player in Blender 5.3 with a recessed platter well, anisotropic vinyl grooves, IK gimbal tonearm, and bake the 16-bar VU meter from `track.wav`."*
- *"Run Lookdev Studio QA on our turntable hardware in both Neutral and Night moonlight rigs, then pack the `.blend` for Linux cloud GPU rendering."*

---

## Out-of-the-Box Quickstart (Zero External Textures)

Generate a fully rigged, animated starter turntable `.blend` (with 3-second stylus drop ritual, integer-revolution vinyl spin, nocturnal lighting, and optional real WAV VU baking) in a single command:

```bash
blender -b --python skills/vinyl-turntable-mv/assets/templates/turntable_kit/starter_scene.py -- \
  --out ./starter_turntable.blend \
  --title "MIDNIGHT GROOVE" \
  --watermark "STUDIO" \
  --frames 300 --fps 30 \
  --wav ./your_song.wav \
  --render-preview ./starter_preview.png
```

![Out-of-the-Box Procedural Starter Scene Render](assets/showcase/starter_kit_preview.jpg)

> *Above: Rendered directly from `starter_scene.py` using 100% procedural Cycles shaders — zero external textures, fonts, or models required.*

### Cinema Edition v2.0 Quickstart (8 Cameras, 3 Acts & Beat-Reactive Lighting)

Generate a complete 8-camera, 3-act transforming retro cinema jazz turntable `.blend` (marquee arch, 35mm dual-reel projector, anti-washout backlit signbox, unfolding begonia doors & grand piano, descending crystal chandelier waltz, native 3D-noise dissolves, and 3-band beat-reactive lighting) with zero external textures:

```bash
# 1. Optional: extract 30 fps 3-band energy (low/mid/high + vocal + onset) & beats from WAV
python skills/vinyl-turntable-mv/scripts/extract_3band_energy.py song.wav --out-dir ./step0 --fps 30

# 2. Build 8-camera Cinema Edition .blend + optional 2x2 Cycles AgX showcase grid
blender -b --python skills/vinyl-turntable-mv/assets/templates/cinema_kit/cinema_stage_jazz.py -- \
  --out ./cinema_jazz_8cam.blend \
  --title "MIDNIGHT JAZZ" --watermark "STUDIO" \
  --frames 600 --fps 30 \
  --energy ./step0/energy_30fps.json --beats ./step0/beats.json \
  --render-showcase ./cinema_showcase_2x2.jpg --samples 48

# 2b. Or generate any of the 4 sculptural retro turntable archetypes / 4 full 16:9 exterior worlds
blender -b --python skills/vinyl-turntable-mv/assets/templates/cinema_kit/retro_turntables_4styles.py -- \
  --style tonglau --out ./tonglau_turntable.blend --render-preview ./tonglau.png

blender -b --python skills/vinyl-turntable-mv/assets/templates/cinema_kit/cinema_worlds_4scenes.py -- \
  --world harbour --out ./world_harbour.blend --render-preview ./harbour.png

# 3. Render across serialized micro-batch cloud GPUs (<= 120f batches, 0s idle, zero-billing teardown)
python skills/vinyl-turntable-mv/scripts/cloud_microbatch_farm.py \
  --blend ./05_cloud.blend --out-dir ./frames_2k \
  --start 1 --end 3000 --res 2560x1440 --samples 64 --gpu G4 --workers 2 --batch-size 120

# 4. Assemble Clean / Master / Share BT.709 MP4 trio with synced ASS subtitles, cosine ND scrim & 12f QC sheet
python skills/vinyl-turntable-mv/scripts/master_with_subtitles.py \
  --frames ./frames_2k --start 1 --end 3000 --fps 30 \
  --audio ./song_master.wav --srt ./lyrics_synced.srt --sub-offset -1.14 \
  --slug midnight_jazz_2K30 --out-dir ./deliverables

# 5. Generate lossless 4:3 horizontal (1920x1440) & 3:4 vertical (1242x1656) social covers
python skills/vinyl-turntable-mv/scripts/make_social_covers.py \
  --hero ./frames_2k/f2220.png \
  --strip ./frames_2k/f0870.png ./frames_2k/f1560.png ./frames_2k/f2640.png \
  --strip-labels "ACT I" "ACT II" "ACT III" \
  --artist "ARTIST" --song-line1 "MIDNIGHT" --song-line2 "MELODY" \
  --tagline "3D MINIATURE TURNTABLE MV" --badge "8-CAM CUT" \
  --out-dir ./deliverables/covers --include-9x16
```

### Analyze Audio & Bake VU Meter Standalone

```bash
# 1. Extract BPM, beats, 4-beat downbeat bar phase, and per-bar dB loudness
python skills/vinyl-turntable-mv/scripts/analyze_beats.py song.wav step0/beats.json

# 2. Align per-character / per-word vocal onsets + optional click-check WAV
python skills/vinyl-turntable-mv/scripts/align_char_onsets.py song.wav lyrics.srt step0/char_onsets.json \
  --click-out step0/onsets_check.wav

# 3. Inspect 16-bar hardware VU meter ballistics from pure Python stdlib (zero pip packages!)
python skills/vinyl-turntable-mv/scripts/vu_meter_baker.py song.wav --frame-start 1 --frame-end 900 --fps 30
```

### Lookdev Studio QA, Cloud Pack & Deterministic Render

```bash
# Headless dual-light Lookdev Studio (material ball calibration + Night/Neutral turntable QA)
blender -b --python skills/vinyl-turntable-mv/assets/templates/turntable_kit/lookdev_studio.py -- \
  --target all --out ./lookdev_qa --samples 48

# Pack all textures & fonts, strip VSE audio, save compressed Linux-ready .blend
blender -b ./04_anim_full.blend --python skills/vinyl-turntable-mv/scripts/pack_for_cloud.py -- \
  --out ./05_cloud.blend --report ./pack_report.json

# 3-frame probe first, then resumable Cycles OptiX + OIDN GPU batch render
blender -b ./05_cloud.blend --python skills/vinyl-turntable-mv/scripts/render_batch_optix.py -- \
  --start 1 --end 300 --out ./frames --samples 96 --res 1920x1080 --probe

# Deterministic FFmpeg BT.709 master mux + automatic ffprobe frame/drift check
python skills/vinyl-turntable-mv/scripts/mux_master_mp4.py \
  --frames ./frames --start 1 --end 300 --fps 30 \
  --audio ./song.wav --out ./master_1080p30.mp4 --crf 12
```

---

## Key Engineering Highlights

- **Strict Mechanical & Clearance Contract**: `3.00 × 2.48` stepped lacquer plinth (`z = -0.470..-0.050`), real recessed platter well (`r = 1.052`), 72-dot stepped bronze platter rim (`r = 1.000..1.045`), flush vinyl plane (`Z0 = 0.000`), optional 8-sector outer stage ring (`r = 0.970..1.300`), and corner controls guaranteed collision-free (`sqrt(x² + y²) > 1.38`).
- **Exact Gimbal Stylus IK**: Decoupled Z-yaw and Y-pitch Empty pivots solve `p_tip_local = R_y(-pitch_play) @ (arm_l, 0, dz)` so the sapphire stylus lands cleanly at `(head_r, head_deg, z = 0.004)` with zero gimbal twist.
- **Physical Anisotropic Micro-Groove Vinyl Shader**: Radial `ShaderNodeTangent` dual-fan speculars, 1D radial noise acoustic track bands, smooth inter-track silent gaps, and high-frequency concentric micro-groove bump — 100% procedural.
- **Zero-Dependency Dual-Band WAV VU Ballistics**: Pure Python `wave + struct + math` (runs natively inside Blender's embedded Python!) combining 180 Hz two-pole low-pass kick punch, soft-knee analog compression, p08/p82 auto-calibration, fast-attack/slow-release ballistics, 4-frame peak-hold decay, and fast `foreach_set` Blender 5.x Layered Action baking.
- **8-Camera Zero-Smear Cinema Rig & 3D-Noise Dissolves (v2.0)**: Switches 8 independent cameras cleanly via `scene.timeline_markers` (eliminating Cycles Motion Blur cut-smear), transitions between 3 transforming acts with a native C++ `AVERAGE`-driven 3D spherical + Perlin noise dissolve (works without `--enable-autoexec`), and pulses marquee bulbs, neon tubes, rim lights, and chandelier prisms across 3 audio bands while holding front signbox fill constant.
- **Anti-Washout Backlit Signbox & Serialized Cloud Micro-Batch Farm (v2.0)**: Calibrated near-black diffuse + `Gamma 1.60` emissive signbox + `Fresnel * 0.08` glass stays razor-sharp under `AgX` + `Fog Glow`; `cloud_microbatch_farm.py` serializes session locks, overlaps `<= 120`-frame downloads for `0 s` GPU idle, auto-requeues transient drops, and enforces `Active assignments: 0` zero-billing verification.
- **Blender 5.x Production Safeguards**: Layered Actions (`layers -> strips -> channelbags -> fcurves`), Blender 5.3 `CompositorNodeGlare` socket compatibility, `scene.render.use_persistent_data = True`, Linux-safe `OPENIMAGEDENOISE` GPU denoising, and FFmpeg 9+ `-fps_mode passthrough`.

---

## Repository Layout

```text
vinyl-turntable-mv/
├── README.md
├── README.zh-CN.md
├── LICENSE
├── assets/
│   └── showcase/                            # 100% procedural Cycles AgX showcase renders (v1 & v2)
├── skills/
│   └── vinyl-turntable-mv/
│       ├── SKILL.md                         # Concise Agent Skill entry point & 7-step SOP
│       ├── references/                      # Progressive-disclosure technical manuals
│       │   ├── coordinate-and-hardware-spec.md
│       │   ├── stage-and-animation-playbook.md
│       │   ├── lookdev-and-materials.md
│       │   ├── render-and-delivery-pipeline.md
│       │   └── cinema-multicam-and-cloud-farm.md
│       ├── scripts/                         # Standalone CLI tooling
│       │   ├── analyze_beats.py
│       │   ├── extract_3band_energy.py
│       │   ├── align_char_onsets.py
│       │   ├── vu_meter_baker.py
│       │   ├── pack_for_cloud.py
│       │   ├── render_batch_optix.py
│       │   ├── cloud_microbatch_farm.py
│       │   ├── mux_master_mp4.py
│       │   ├── master_with_subtitles.py
│       │   ├── make_social_covers.py
│       │   ├── export_promo_2k.py
│       │   └── colab_render.sh
│       └── assets/templates/
│           ├── turntable_kit/               # Classic v1 procedural hardware & Lookdev studio kit
│           │   ├── __init__.py
│           │   ├── primitives.py
│           │   ├── turntable_hardware.py
│           │   ├── anim_helpers.py
│           │   ├── lookdev_studio.py
│           │   └── starter_scene.py
│           ├── cinema_kit/                  # Cinema v2 4-style turntables, 4 worlds & 8-cam stage kit
│           │   ├── __init__.py
│           │   ├── cinema_audio_driver.py
│           │   ├── cinema_turntable.py
│           │   ├── retro_turntables_4styles.py
│           │   ├── cinema_worlds_4scenes.py
│           │   └── cinema_stage_jazz.py
│           └── project_layout/
│               └── timeline_schema.json
└── tests/
    └── test_skill_kit.py                    # Unit tests + AST check + link & privacy audit
```

---

## Testing

```bash
python tests/test_skill_kit.py
```

Verifies:
- `vu_meter_baker.py` ballistic behavior on synthetic kick/verse/chorus PCM WAVs (pure stdlib)
- `analyze_beats.py` BPM & downbeat phase accuracy on synthetic 120 BPM click tracks (when NumPy/SciPy installed)
- Valid Python syntax across every script & template module
- Valid `SKILL.md` YAML frontmatter & relative link integrity
- Zero leaked local paths, private IPs, or personal emails

---

## License

MIT License — see [LICENSE](LICENSE).
