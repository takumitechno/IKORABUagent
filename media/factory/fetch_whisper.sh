#!/usr/bin/env bash
# Fetch the faster-whisper "small" model (CTranslate2, int8; MIT) used by `factory.py hear` to check what the
# synthesised voice actually says. Hugging Face is not reachable from the cloud sessions, so the model comes from
# the npm packages @skillninja/shortmovie-telop-model-p0..p3 (four parts, joined and checked against model.sha256).
set -euo pipefail
cd "$(dirname "$0")"
dest=models/whisper_small
[ -f "$dest/model.bin" ] && { echo "$dest ready"; exit 0; }
tmp=$(mktemp -d)
for k in 0 1 2 3; do
  curl -fsS -o "$tmp/p$k.tgz" "https://registry.npmjs.org/@skillninja/shortmovie-telop-model-p$k/-/shortmovie-telop-model-p$k-1.0.0.tgz"
  mkdir -p "$tmp/x$k" && tar xzf "$tmp/p$k.tgz" -C "$tmp/x$k"
done
mkdir -p "$dest"
cat "$tmp"/x0/package/model.bin.part0 "$tmp"/x1/package/model.bin.part1 "$tmp"/x2/package/model.bin.part2 \
    "$tmp"/x3/package/model.bin.part3 > "$dest/model.bin"
cp "$tmp"/x0/package/{config.json,tokenizer.json,vocabulary.json,preprocessor_config.json,LICENSE} "$dest/"
echo "$(cat "$tmp"/x0/package/model.sha256)  $dest/model.bin" | sha256sum -c -
rm -rf "$tmp"
pip install -q faster-whisper
echo "$dest ready"
