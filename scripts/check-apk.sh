#!/usr/bin/env bash
#
# Check a built APK: every ELF file in it is 16 KiB aligned (16 KiB page-size devices), it has
# the offline documentation and the Lean console's page with the levels' code, and, with SIGNED set, its signatures
# verify.
#
#   scripts/check-apk.sh APK
#
# Environment: ANDROID_NDK_HOME (llvm-readelf); ANDROID_HOME (apksigner, for a signed APK).
set -euo pipefail
APK="${1:?usage: scripts/check-apk.sh APK}"
READELF="$(ls "${ANDROID_NDK_HOME:?set ANDROID_NDK_HOME}"/toolchains/llvm/prebuilt/*/bin/llvm-readelf | head -1)"
CHECK="$(mktemp -d)"
trap 'rm -rf "$CHECK"' EXIT
unzip -q -o "$APK" 'lib/*' -d "$CHECK"
for f in "$CHECK"/lib/*/*.so; do
  bad=$("$READELF" -lW "$f" | awk '/LOAD/ {print $NF}' | while read -r a; do [ $((a)) -ge 16384 ] || echo "$a"; done)
  [ -z "$bad" ] || { echo "error: $(basename "$f") in the APK has LOAD alignment $bad"; exit 1; }
done
# the offline Mathlib documentation and the Lean console's page (scripts/apk-inputs.sh)
for f in assets/docs/index.html assets/docs/offline-docs.json assets/docs/mathjax/es5/tex-mml-chtml.js \
    assets/console/index.html assets/console/console.js assets/console/LICENSE-unicode-input.txt \
    assets/client/console-sessions.js 'assets/client/console-levels/*'; do
  unzip -l "$APK" "$f" > /dev/null || { echo "error: no $f in the APK"; exit 1; }
done
ls -la "$APK"
if [ -n "${SIGNED:-}" ]; then
  "$(ls -d "$ANDROID_HOME"/build-tools/* | sort -V | tail -1)/apksigner" verify --print-certs "$APK" | sed -n 1,3p
fi
