#!/usr/bin/env bash
# Make a fresh cloud container ready for the video factory (all steps were run and checked in a session):
# fonts, Python packages, the free Kokoro voice and the speech-check model. Safe to run again.
set -euo pipefail
cd "$(dirname "$0")"
pip install -q pillow numpy scipy pyopenjtalk faster-whisper
bash ../recruit-shorts/sales-to-jimu/fetch_fonts.sh
[ -f ../recruit-shorts/sales-to-jimu/kokoro/kokoro-quantized.onnx ] || bash ../recruit-shorts/sales-to-jimu/fetch_kokoro.sh
bash fetch_whisper.sh
echo "factory ready"
