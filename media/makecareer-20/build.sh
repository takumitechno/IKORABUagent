#!/usr/bin/env bash
# Build MakeCareer 20 shorts with the video factory (VOICEVOX 玄野武宏). Usage:
#   bash build.sh specs/MC_02_*.json          # one or more
#   bash build.sh                              # all 20
#   bash build.sh preview specs/MC_02_*.json 0.5 3 8   # contact sheet after a build
set -euo pipefail
cd "$(dirname "$0")"
export MC_MOTION=1 MC_PROJECT="$PWD" MC_SUB_SIZE=60 MC_SUB_MIN=56 MC_SUB_WRAP=phrase MC_LOUDNORM="loudnorm=I=-15:TP=-2:LRA=11"
F=../factory/src/factory.py
if [ "${1:-}" = preview ]; then shift; p=$(realpath "$1"); shift; cd ../factory/src && exec python3 factory.py preview "$p" "$@"; fi
if [ $# -eq 0 ]; then set -- specs/MC_*.json; fi
paths=(); for f in "$@"; do paths+=("$(realpath "$f")"); done
cd ../factory/src && python3 factory.py build "${paths[@]}"
