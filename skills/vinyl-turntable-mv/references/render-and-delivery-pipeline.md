# Render & Delivery Pipeline

This document details the cross-platform packaging, Cycles GPU rendering, multi-machine split strategy, and FFmpeg BT.709 verification pipeline proven in production.

---

## 1. Non-Destructive Milestone Archiving

Never overwrite your only `.blend` file during late-stage lookdev or animation polish. Maintain sequential immutable milestones:

```text
02_blender/
├── 01_blocking.blend        # Spatial envelope, camera lock, proxy volumes
├── 02_lookdev.blend         # Final hardware + miniature assets + Lookdev QA passed
├── 03_anim_part1.blend      # First half choreography verified on contact sheet
├── 04_anim_full.blend       # Full choreography + baked WAV VU + seamless loop verified
└── 05_cloud.blend           # Packed textures/fonts, VSE stripped, compress=True
```

---

## 2. Three-Step Linux Cloud Packaging (`pack_for_cloud.py`)

When moving a `.blend` authored on Windows/macOS to a headless Linux GPU worker (Colab, RunPod, Vast, or render farm):

1. **Pack ALL external images & fonts**: Runs `bpy.ops.file.pack_all()` and verifies zero external fonts (e.g., CJK TTFs from `C:\Windows\Fonts\`) or textures remain unpacked.
2. **Strip VSE sound strips**: Cloud nodes output PNG sequences only; stripping audio avoids cross-platform codec/path warnings and slims the `.blend`.
3. **Save compressed (`compress=True`)**: Typically cuts `.blend` transfer size by 50–60% (e.g., ~75 MB → ~35 MB).

```bash
blender -b 04_anim_full.blend --python scripts/pack_for_cloud.py -- \
  --out 05_cloud.blend --report pack_report.json
```

Verify `"ok": true` in `pack_report.json` before uploading.

---

## 3. Cycles 5.x GPU Settings & 3-Frame Probe Gate

Before committing hours of GPU time, ALWAYS run a **3-frame probe** (`--probe`: renders `start`, `mid`, `end`):

```bash
blender -b 05_cloud.blend --python scripts/render_batch_optix.py -- \
  --start 1111 --end 3150 --out ./probe_frames --samples 96 --res 1920x1080 --probe
```

Key verified Cycles 5.x settings encoded in `render_batch_optix.py`:
- **Compute backend order**: `OPTIX` → `CUDA` → `HIP` → `METAL` → `CPU`.
- **Denoiser**: `OPENIMAGEDENOISE` with `scene.cycles.denoising_use_gpu = True` — matches Windows OptiX Denoiser quality while avoiding missing `nvoptix.bin` crashes inside minimal Linux Docker/Colab containers.
- **Persistent Data**: `scene.render.use_persistent_data = True` (note: moved from `scene.cycles` to `scene.render` in Blender 5.x; cuts per-frame BVH rebuild overhead dramatically!).
- **Samples**: `96 spp` + `use_adaptive_sampling = True` (`adaptive_threshold = 0.015`) is the sweet spot for nocturnal miniature scenes with AgX + OIDN GPU (~2.8 s/frame at 1080p on high-end RT-core GPUs, ~7–10 s/frame on midrange RTX GPUs).

Inspect the 3 probe PNGs before full rendering:
- Fonts rendered identically (no fallback glyph tofu boxes)?
- Exposure, moonlight rim, and VU emission match local Lookdev?
- `frame_start` and `frame_end` match visually for loop closure?

---

## 4. Resumable Local / Cloud & Dual-Machine Relay

`render_batch_optix.py` supports interruption and multi-machine splitting safely:
- **Resumable skip**: Any existing PNG >= `10 KB` (`--min-bytes 10240`) is automatically skipped.
- **Atomic writes**: Renders to `.tmp_frame_XXXX.png` then `os.replace()` into `frame_XXXX.png` so a killed process never leaves a half-written PNG.
- **Graceful stop**: Pass `--stop-file ./STOP_RENDER.txt`; touching that file lets the current frame finish cleanly and exits before the next frame.
- **Dual-machine split**: When splitting a range (e.g., local GPU renders `1111..1637`, cloud GPU renders `1638..3150`), ALWAYS place the two adjacent seam frames (`1637` and `1638`) side-by-side and verify zero color/exposure/denoiser jump before final muxing.
- **Cloud transfer tip**: On session-timed cloud runtimes (like Colab), keep download bundles small (`<= 200` frames per archive) and sync each completed frame or micro-batch to persistent storage so you never lose progress on idle disconnect.

---

## 5. Deterministic FFmpeg BT.709 Master & Share Muxing

`scripts/mux_master_mp4.py` verifies every single PNG frame exists and exceeds `min_bytes`, then encodes with FFmpeg 7/8/9+ safe flags:

- **Master (`--crf 12`)**: Archival visually-lossless H.264, `yuv420p`, explicit `bt709` color space/primaries/transfer/range, `-fps_mode passthrough` (never deprecated `-vsync 0`), `AAC 320 kbps @ 48 kHz`, `+faststart`.
- **Share (`--crf 16`)**: Platform-ready upload size with crisp dark-gradient preservation.
- **Exact Audio Alignment**: Automatically seeks audio to `start_sec = (frame_start - 1) / fps` for duration `(frame_end - frame_start + 1) / fps`.
- **Automatic `ffprobe` Verification**: Asserts `nb_frames == expected_frames` and prints A/V duration drift in milliseconds (target `<= 5 ms`).

```bash
# Master archive
python scripts/mux_master_mp4.py --frames ./frames --start 1111 --end 3150 --fps 30 \
  --audio ./01_audio_refs/song.wav --out ./03_deliverables/master_1080p30.mp4 --crf 12

# Web/social share copy
python scripts/mux_master_mp4.py --frames ./frames --start 1111 --end 3150 --fps 30 \
  --audio ./01_audio_refs/song.wav --out ./03_deliverables/share_1080p30.mp4 --crf 16
```
