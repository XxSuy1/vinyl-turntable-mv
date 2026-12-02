# Cinema Edition: Multi-Camera Choreography, Beat-Reactive Lighting & Cloud Micro-Batch Farm

Production engineering manual distilled from a shipped multi-story 2K30 (`2560×1440`, `3,000` frames, `64 spp` Cycles OptiX + OIDN GPU + Motion Blur `0.40`) retro cinema turntable series.

---

## 1. Zero-Smear Multi-Camera Cuts Under Cycles Motion Blur

When Cycles Motion Blur (`scene.render.use_motion_blur = True`, `motion_blur_shutter = 0.40`) is active, keyframing an abrupt teleport on a single camera object across adjacent frames produces severe streaking/smear on cut frames.

- **Solution (`cinema_audio_driver.bind_camera_cuts`)**: Author **independent camera objects** (`Cam_01_Master`, `Cam_02_Projector_35mm`, ..., `Cam_08_TopCrane_Ballroom`), animate each camera gently within its own hold window, and switch the active camera exclusively via `scene.timeline_markers` (`marker.camera = cam_obj`).
- **Editorial rhythm**: Keep every shot hold `>= 7 s` (`>= 210` frames @ 30 fps) for poetic lyrical tracks, reserve `Cam_01_Master` for both the opening (`f_start`) and closing (`f_end`) loop anchors, and run an automated raycast sightline check across all cameras before launching cloud renders.

---

## 2. Three-Band Beat-Reactive Lighting & Anti-Washout Backlit Signboxes

### 2.1 Three-Band Modulation Contract (`extract_3band_energy.py`)
Split the master WAV into normalized 30 fps curves (`rms`, `bass`, `mid`, `vocal`, `high`, `onset_flux`) plus snapped `beats_frame`:

| Frequency Band | Target Scene Lighting Elements | Modulation Guardrail |
| :--- | :--- | :--- |
| **Low (`20–200 Hz`)** | 3-phase marquee arch chase bulbs, dual-tone neon tubes, veranda storm lanterns | Always multiply delta by `loop_envelope(f)` so `f_start == f_end` |
| **Mid / Vocal (`200–3200 Hz`)** | 35mm projector Tyndall beam, key light breathing, alternating cool/warm cinema rim accents | Hold front fill strictly constant (`CM_Front_Fill_Const`) |
| **High / Onset (`2–12 kHz`)** | Chandelier crystal prisms, floating candle orbs, ballroom floor pulse rings | Keep emissive peaks balanced against Compositor `Fog Glow` (`threshold = 2.1`, `strength = 0.26`) |

### 2.2 Anti-Washout Backlit Signbox & Front Glass Recipe (`AgX` + `Fog Glow`)
Standard diffuse white decals wash out into flat grey/white under key lights and Fog Glow bloom. Use this calibrated recipe (`cinema_turntable.make_anti_washout_signbox_mat`):
- `Principled BSDF`: `Base Color = (0.008, 0.008, 0.008)`, `Roughness = 0.72`, `Specular IOR Level = 0.02`, `Coat Weight = 0.0`
- Artwork / procedural ramp routed through `Gamma = 1.60` (optional `HSV Sat = 1.28 / Val = 0.92`) into `Emission Color` at `Emission Strength = 0.78`
- Protective glass pane: `MixShader(Transparent, Glossy(rough=0.06), fac=Fresnel(IOR=1.48) * 0.08)`

---

## 3. Native C++ `AVERAGE` 3D-Noise Field Dissolve Transitions

Avoid 2D planar radial wipes (which leave visible pinwheel seams on 3D miniature architecture) and avoid Python driver expressions (which break whenever headless cloud renders run without `--enable-autoexec`):

- Use `cinema_audio_driver.inject_collection_dissolve(objs, ctrl_obj_name, mode='GROW'|'REBUILD'|'BURN'|'ERODE')`.
- Drives world-space `length(P - center) / max_radius + noise_amp * (Perlin3D(P) - 0.5)` against a threshold mapped from an Empty controller's `scale.x` via Blender's native C++ `AVERAGE` driver.
- Guarantees `progress = 0` is 100% transparent (zero glow leak), `progress = 1` restores the original shader intact, and `0 < progress < 1` illuminates an organic glowing dissolution rim.
- Set `scene.cycles.transparent_max_bounces >= 24` to eliminate black shadow pockets inside stacked translucent layers.

---

## 4. Blender 5.3 Production & Windows Gotchas

1. **Destructive Scene Edits Offline Only**: Calling `bpy.data.objects.remove` over live Blender 5.3 MCP sessions can trigger `EXCEPTION_ACCESS_VIOLATION` (`ED_undo_push`). Always execute full rebuilds or object deletions in headless `blender -b` into append-only milestone `.blend` files.
2. **Blender 5.3 Compositor Glare Node**: `CompositorNodeGlare.glare_type` and `.quality` migrated to input sockets (`glare.inputs["Type"].default_value = "Fog Glow"`, `NodeGroupOutput` instead of `CompositorNodeComposite`). Always guard with `hasattr()` for 4.x/5.x compatibility (see `cinema_turntable.setup_fog_glow_compositor`).
3. **Launching Visible Desktop GUI on Windows**: Background child processes (`Start-Process`, WMI, daemon tasks) often run hidden in Session 0 (`MainWindowHandle = 0`). Use `explorer.exe "<absolute_path.blend>"` when opening a persistent interactive window.

---

## 5. Serialized Micro-Batch Cloud Render Farm (`cloud_microbatch_farm.py`)

When rendering multi-thousand-frame 2K sequences across cloud GPUs (e.g. Colab `G4` / `L4`) and an optional secondary SSH GPU workstation:

1. **Strict Slot & Cost Guardrails**: Cap concurrent cloud GPUs at **`<= 2`**, never pass `--high-mem`, and never silently downgrade a requested GPU tier (queue cleanly until capacity opens unless the user explicitly approves fallback).
2. **Serialized Session Locking**: Wrap every session create/stop command in a mutex/file lock so parallel workers never corrupt local session registries (`sessions.json`).
3. **Micro-Batches + Overlapped Download (`0 s` GPU Idle)**: Keep batches **`<= 120` frames** and download completed `.tar` archives on a background thread while the GPU immediately launches the next batch — preventing ~20-minute cloud idle reclaims and preserving progress on transient WebSocket/503 disconnects via automatic requeue.
4. **Polite Secondary SSH GPU Sharing**: Probe remote `nvidia-smi` VRAM usage and active Blender count before dispatching; yield immediately when another GPU workload is present, and run headless `blender -b` only (max 1 process).
5. **Mandatory Zero-Billing Shutdown Verification**: Always run `colab stop` inside a `try/finally` block (unless `--keep-warm` is explicitly requested for an immediate back-to-back handoff) and verify **both** `colab status` (`No active sessions`) and `colab usage` (`Active assignments: 0`, `Usage rate: 0.00/hr`).

---

## 6. Post-Production Synced Subtitles, Master QC & Social Covers

1. **Zero VSE Subtitles — Burn in FFmpeg (`master_with_subtitles.py`)**:
   - Calibrate `.srt` vocal onset alignment (`--sub-offset`) before burning styled `.ass`.
   - When bottom hardware artwork occupies `y = 85%..98%`, place bold warm-ivory subtitles (`Alignment = 8`) at top-center over a smooth **cosine ND scrim** (`y = 0..128 px`, `max_alpha = 0.46`) so captions stay razor-sharp across bright arches and curtains.
   - Always generate a 12-frame `master_verify_sheet.png` decoded directly from final `master.mp4`, check `RAW` and `MP4` `f_start <-> f_end` `MAD / PSNR`, verify `<= 5 ms` A/V drift via `ffprobe`, and visually inspect before delivery.
2. **Lossless Social Covers (`make_social_covers.py`)**:
   - **Horizontal**: strictly **`4:3` (`1920×1440`)** — provide both cinema-framed (100% uncropped `16:9` render width) and full-bleed variants.
   - **Vertical profile grid**: **`3:4` (`1242×1656`)** — dedicate the largest visual hierarchy to **Artist (high-contrast badge) + Complete Song Title** (split into two giant lines filling the lower block so viewers identify the song immediately on a 3-column mobile profile grid).
   - **Clean Covers**: keep personal/creator watermarks off song covers; integrate the maker nameplate subtly inside the 3D hardware scene instead.
