#!/usr/bin/env bash
set -euo pipefail
dest="$(realpath -m "$1")"
here="$(cd "$(dirname "$0")" && pwd)"
test ! -e "$dest"
git init -q "$dest"
git -C "$dest" fetch --no-tags --depth=1 https://github.com/reisxd/TizenTube.git f99945a84ff767bf14ad8c1146e8e3fd49a3d628
git -C "$dest" checkout -q --detach FETCH_HEAD
test "$(git -C "$dest" rev-parse HEAD)" = f99945a84ff767bf14ad8c1146e8e3fd49a3d628
git -C "$dest" apply --check "$here/patches/tizentube-voice.patch"
git -C "$dest" apply "$here/patches/tizentube-voice.patch"
cd "$dest/mods"
npm ci --ignore-scripts --legacy-peer-deps
node --test test/yandexVoice*.test.js features/yandexNativeAudio.test.js
npm run build
