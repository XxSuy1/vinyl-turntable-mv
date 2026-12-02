#!/usr/bin/env bash
# ==============================================================================
# Generic Linux Cloud GPU Renderer for Blender 5.3 Cycles OptiX (Colab / RunPod / Vast)
#
# Features:
# - Installs and caches official Blender 5.3.0 Linux x64 binary
# - Copies packed .blend to fast local NVMe before rendering
# - Runs resumable Cycles OptiX + OpenImageDenoise GPU + Persistent Data
# - Atomically syncs completed PNG frames to persistent storage / output dir
# - Optionally muxes BT.709 H.264 + AAC 320k MP4 via FFmpeg
#
# Usage:
#   BLEND_PATH=/path/to/scene_cloud.blend \
#   OUT_DIR=/path/to/frames \
#   FRAME_START=1 FRAME_END=900 SAMPLES=96 \
#   bash colab_render.sh
# ==============================================================================
set -euo pipefail

BLEND_PATH="${BLEND_PATH:?Set BLEND_PATH to your packed .blend file}"
OUT_DIR="${OUT_DIR:?Set OUT_DIR to your persistent frame output directory}"
AUDIO_PATH="${AUDIO_PATH:-}"
MP4_OUT="${MP4_OUT:-}"

BLENDER_VER="${BLENDER_VER:-5.3.0}"
BLENDER_MAJOR="${BLENDER_VER%.*}"
BLENDER_CACHE="${BLENDER_CACHE:-/tmp/blender-${BLENDER_VER}-linux-x64.tar.xz}"
BLENDER_DIR="/opt/blender-${BLENDER_MAJOR}"
BLENDER_BIN="${BLENDER_DIR}/blender"

FRAME_START="${FRAME_START:-1}"
FRAME_END="${FRAME_END:-300}"
FPS="${FPS:-30}"
SAMPLES="${SAMPLES:-96}"
RES_X="${RES_X:-1920}"
RES_Y="${RES_Y:-1080}"
PROBE="${PROBE:-0}"

WORK_DIR="${WORK_DIR:-/tmp/blender_cloud_work}"
mkdir -p "$WORK_DIR" "$OUT_DIR" "$(dirname "$BLENDER_CACHE")"

GPU_NAME="$(nvidia-smi --query-gpu=name --format=csv,noheader 2>/dev/null | head -n1 || echo 'CPU')"
echo "[cloud_render] GPU=${GPU_NAME} | range=${FRAME_START}..${FRAME_END} | ${RES_X}x${RES_Y} @ ${SAMPLES}spp"

# 1. Install or reuse Blender Linux x64
if [ ! -x "$BLENDER_BIN" ]; then
  if [ ! -f "$BLENDER_CACHE" ]; then
    echo "[cloud_render] Downloading Blender ${BLENDER_VER}..."
    URL="https://download.blender.org/release/Blender${BLENDER_MAJOR}/blender-${BLENDER_VER}-linux-x64.tar.xz"
    wget -q --show-progress -O "${BLENDER_CACHE}.part" "$URL"
    mv -f "${BLENDER_CACHE}.part" "$BLENDER_CACHE"
  fi
  mkdir -p "$BLENDER_DIR"
  tar -xf "$BLENDER_CACHE" --strip-components=1 -C "$BLENDER_DIR"
fi

# 2. Copy packed .blend to local NVMe for fast load
LOCAL_BLEND="${WORK_DIR}/scene.blend"
cp -f "$BLEND_PATH" "$LOCAL_BLEND"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DRIVER="${SCRIPT_DIR}/render_batch_optix.py"

EXTRA_FLAGS=()
if [ "$PROBE" = "1" ]; then
  EXTRA_FLAGS+=(--probe)
fi

"$BLENDER_BIN" -b "$LOCAL_BLEND" --python "$DRIVER" -- \
  --start "$FRAME_START" \
  --end "$FRAME_END" \
  --out "$OUT_DIR" \
  --samples "$SAMPLES" \
  --res "${RES_X}x${RES_Y}" \
  --denoiser OPENIMAGEDENOISE \
  "${EXTRA_FLAGS[@]}"

# 3. Optional FFmpeg BT.709 master mux
if [ -n "$MP4_OUT" ] && [ "$PROBE" != "1" ]; then
  MUX_ARGS=(
    --frames "$OUT_DIR"
    --start "$FRAME_START"
    --end "$FRAME_END"
    --fps "$FPS"
    --out "$MP4_OUT"
    --crf 12
  )
  if [ -n "$AUDIO_PATH" ] && [ -f "$AUDIO_PATH" ]; then
    MUX_ARGS+=(--audio "$AUDIO_PATH")
  fi
  python3 "${SCRIPT_DIR}/mux_master_mp4.py" "${MUX_ARGS[@]}"
fi

echo "[cloud_render] DONE."
