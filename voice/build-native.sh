#!/usr/bin/env bash
set -euo pipefail
: "${UPSTREAM_TAG:?}" "${RUNNER_TEMP:?}"
[[ "$UPSTREAM_TAG" =~ ^v[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}$ ]]
root="$(cd "$(dirname "$0")" && pwd)"
target="$RUNNER_TEMP/cobalt-voice"
mkdir -p "$target"
# Full Chromium Android checkout/build needs a dedicated large-volume runner.
free="$(df -Pk "$target" | awk 'END {print $4}')"
(( free >= 104857600 )) || { echo 'Need 100 GiB free disk space'; exit 2; }
for cmd in gperf pkg-config clang python3 node npm git; do command -v "$cmd"; done
export DEPOT_TOOLS_UPDATE=0 DEPOT_TOOLS_REPORT_BUILD=0 DEPOT_TOOLS_COLLECT_METRICS=0 GIT_TERMINAL_PROMPT=0
bash "$root/build-module.sh" "$target/module"
cd "$target"
git init -q depot_tools
git -C depot_tools fetch -q --no-tags --depth 1 https://chromium.googlesource.com/chromium/tools/depot_tools.git be8aec34dad7e6c813e9f62e657c187b5936b30d
git -C depot_tools checkout -q --detach FETCH_HEAD
export PATH="$target/depot_tools:$PATH"
git clone --filter=blob:none --single-branch --depth=1 --branch "$UPSTREAM_TAG" https://github.com/reisxd/TizenTubeCobalt.git src
sha="$(git -C src rev-parse HEAD)"
gclient config --name=src --unmanaged https://github.com/reisxd/TizenTubeCobalt.git
printf "target_os = ['android']\ntarget_cpu = ['x64', 'arm64']\n" >> .gclient
gclient sync --no-history --nohooks --jobs 4 --revision "src@$sha"
gclient runhooks
test "$(git -C src rev-parse HEAD)" = "$sha"
python3 "$root/prepare-ci.py" "$target/src" "$sha" "$target/module/dist/userScript.js" --upstream-version "$UPSTREAM_TAG"
cd src
export PATH="$target/src/third_party/depot_tools:$PATH"
if ! test -s third_party/depot_tools/python3_bin_reldir.txt; then
 (source third_party/depot_tools/bootstrap_python3; bootstrap_python3)
fi
python3 "$root/repair-android-resources.py" "$target/src"
umask 077
mkdir -p out/voice-ci-signing
third_party/jdk/current/bin/keytool -genkeypair -noprompt -storetype PKCS12 \
  -keystore out/voice-ci-signing/debug.keystore -storepass android -keypass android \
  -alias androiddebugkey -keyalg RSA -keysize 2048 -validity 10 -dname 'CN=Cobalt Voice Temporary CI Build'
cobalt/build/gn.py -p android-arm64 -c qa --no-rbe
autoninja -j "${COBALT_JOBS:-10}" -C out/android-arm64_qa cobalt/android:cobalt_apk
mkdir -p "$GITHUB_WORKSPACE/voice-output"
cp out/android-arm64_qa/apks/Cobalt.apk "$GITHUB_WORKSPACE/voice-output/candidate.apk"
printf '%s\n' "$sha" > "$GITHUB_WORKSPACE/voice-output/upstream-revision.txt"
(
 cd "$GITHUB_WORKSPACE/voice-output"
 sha256sum candidate.apk upstream-revision.txt > SHA256SUMS
)
