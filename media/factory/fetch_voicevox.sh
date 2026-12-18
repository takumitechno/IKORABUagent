#!/usr/bin/env bash
# Install VOICEVOX CORE (CPU, Linux x64) for the `voicevox` voice of the video factory. Free; every voice needs a
# credit such as 「VOICEVOX:玄野武宏」 in the post (see README.txt / TERMS.txt that land in the target folder).
#
# Everything comes from the official GitHub releases, at pinned versions. The layout is the one the official
# downloader (download-linux-x64 of voicevox_core 0.17.1) produces:
#   onnxruntime/lib/libvoicevox_onnxruntime.so.<ver>   VOICEVOX/onnxruntime-builder  voicevox_onnxruntime-1.23.2
#   dict/open_jtalk_dic_utf_8-1.11/                    r9y9/open_jtalk               v1.11.1
#   models/vvms/<n>.vvm, models/README.txt, TERMS.txt  VOICEVOX/voicevox_vvm         0.17.1
# plus the Python wheel voicevox_core 0.17.1 (cp310-abi3, manylinux_2_34). The downloader binary itself is not run
# here (it only fetches these same assets); this script reads the asset names the downloader would pick.
#
# Only the voice models the factory uses are fetched by default (about 60 MB each). Override with
#   VVMS="1 4 9 12 21" bash fetch_voicevox.sh      (file numbers: see the table in models/README.txt)
# Safe to run again: finished parts are skipped.
set -euo pipefail
cd "$(dirname "$0")"
CORE=0.17.1
ORT=1.23.2
DIC=1.11.1
VVM=0.17.1
VVMS=${VVMS:-"1 4 12 21"}   # 1 冥鳴ひまり / 4 玄野武宏・剣崎雌雄 / 12 雀松朱司・麒ヶ島宗麟 / 21 東北ずん子・きりたん・イタコ
dest=${VOICEVOX_DIR:-../recruit-shorts/sales-to-jimu/voicevox}
gh=https://github.com
mkdir -p "$dest"
dest=$(cd "$dest" && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT

if ! python3 -c "import voicevox_core" 2>/dev/null; then
  whl=voicevox_core-$CORE-cp310-abi3-manylinux_2_34_x86_64.whl
  curl -fsSL -o "$tmp/$whl" "$gh/VOICEVOX/voicevox_core/releases/download/$CORE/$whl"
  pip install -q "$tmp/$whl"
fi

if ! ls "$dest"/onnxruntime/lib/libvoicevox_onnxruntime.so.* >/dev/null 2>&1; then
  curl -fsSL -o "$tmp/ort.tgz" \
    "$gh/VOICEVOX/onnxruntime-builder/releases/download/voicevox_onnxruntime-$ORT/voicevox_onnxruntime-linux-x64-$ORT.tgz"
  mkdir -p "$dest/onnxruntime"
  tar xzf "$tmp/ort.tgz" -C "$dest/onnxruntime" --strip-components=1
fi

if [ ! -d "$dest/dict/open_jtalk_dic_utf_8-1.11" ]; then
  curl -fsSL -o "$tmp/dic.tgz" "$gh/r9y9/open_jtalk/releases/download/v$DIC/open_jtalk_dic_utf_8-1.11.tar.gz"
  mkdir -p "$dest/dict"
  tar xzf "$tmp/dic.tgz" -C "$dest/dict"
fi

mkdir -p "$dest/models/vvms"
for f in README.txt TERMS.txt; do
  [ -f "$dest/models/$f" ] || curl -fsSL -o "$dest/models/$f" "$gh/VOICEVOX/voicevox_vvm/releases/download/$VVM/$f"
done
for n in $VVMS; do
  [ -f "$dest/models/vvms/$n.vvm" ] && continue
  curl -fsSL -o "$tmp/$n.vvm" "$gh/VOICEVOX/voicevox_vvm/releases/download/$VVM/$n.vvm"
  mv "$tmp/$n.vvm" "$dest/models/vvms/$n.vvm"
done

python3 -c "from voicevox_core.blocking import Onnxruntime; print('voicevox_core ok, onnxruntime file', Onnxruntime.LIB_RECOMMENDED_VERSIONED_FILENAME)"
echo "voicevox ready in $dest (models: $(ls "$dest/models/vvms" | tr '\n' ' '))"
