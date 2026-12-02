# vinyl-turntable-mv

[![Agent Skills](https://img.shields.io/badge/Agent_Skills-Compatible-2ea44f?style=flat-square)](https://agentskills.io)
[![Blender](https://img.shields.io/badge/Blender-5.3%20%7C%204.x-EA7600?style=flat-square&logo=blender&logoColor=white)](https://www.blender.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg?style=flat-square)](LICENSE)

**English** | [简体中文](README.zh-CN.md)

An open-source [Agent Skill](https://agentskills.io) and procedural Blender Python toolkit for building **seamless-loop miniature vinyl turntable music videos** — distilled from a shipped 68-second, 2,040-frame Cycles OptiX production (*Bridge of Fate* / 《缘分一道桥》).

Give your coding agent a song (`.wav`), lyrics, and a visual theme; it brings the complete engineering playbook, zero-dependency procedural turntable hardware, real WAV-driven 16-bar VU meter ballistics, dual-light Lookdev QA studio, Blender 5.x Layered Action animation helpers, cross-platform cloud `.blend` packer, and deterministic FFmpeg BT.709 delivery scripts.

![Procedural Lookdev Showcase — Night Hero, Macro VU & Controls, Neutral Geometry QA & 10-Material AgX Calibration Board](assets/showcase/hero_showcase_2x2.jpg)

> *Above: 100% procedural Cycles AgX renders generated directly by the bundled `lookdev_studio.py` (night moonlight hero → macro VU & fascia close-up → neutral geometry & vinyl micro-groove audit → 10-material PBR calibration board) — zero external textures, fonts, or third-party assets required.*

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
- **Blender 5.x Production Safeguards**: Layered Actions (`layers -> strips -> channelbags -> fcurves`), `scene.render.use_persistent_data = True`, Linux-safe `OPENIMAGEDENOISE` GPU denoising, and FFmpeg 9+ `-fps_mode passthrough`.

---

## Repository Layout

```text
vinyl-turntable-mv/
├── README.md
├── README.zh-CN.md
├── LICENSE
├── assets/
│   └── showcase/                            # Production reference frames & procedural starter preview
├── skills/
│   └── vinyl-turntable-mv/
│       ├── SKILL.md                         # Concise Agent Skill entry point & 7-step SOP
│       ├── references/                      # Progressive-disclosure technical manuals
│       │   ├── coordinate-and-hardware-spec.md
│       │   ├── stage-and-animation-playbook.md
│       │   ├── lookdev-and-materials.md
│       │   └── render-and-delivery-pipeline.md
│       ├── scripts/                         # Standalone CLI tooling
│       │   ├── analyze_beats.py
│       │   ├── align_char_onsets.py
│       │   ├── vu_meter_baker.py
│       │   ├── pack_for_cloud.py
│       │   ├── render_batch_optix.py
│       │   ├── mux_master_mp4.py
│       │   └── colab_render.sh
│       └── assets/templates/
│           ├── turntable_kit/               # Reusable procedural Blender hardware & animation kit
│           │   ├── __init__.py
│           │   ├── primitives.py
│           │   ├── turntable_hardware.py
│           │   ├── anim_helpers.py
│           │   ├── lookdev_studio.py
│           │   └── starter_scene.py
│           └── project_layout/
│               └── timeline_schema.json
└── tests/
    └── test_skill_kit.py                    # Unit tests + AST check + hardcoded-path audit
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
