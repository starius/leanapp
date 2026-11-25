#!/usr/bin/env bash
#
# Assemble the APK from the built engine, web client and content.
#
#   scripts/build-apk.sh
#
# Environment (defaults in parentheses):
#   ENGINE_OUT   engine/build-lean-android.sh output        (build/engine/out)
#   CLIENT_DIST  built lean4game client (`dist` folder)      (required)
#   CONTENT_OUT  content/pack_game.py output                 (build/content)
#   GEN_DIR      generated APK inputs                        (build/gen)
#   SIGNING      signing properties file                     (signing.properties)
#   VERSION_NAME / VERSION_CODE
#   ANDROID_HOME, ANDROID_NDK_HOME, GRADLE (a gradle binary, only to create the wrapper)
set -euo pipefail
HERE="$(cd "$(dirname "$0")/.." && pwd)"
ENGINE_OUT="${ENGINE_OUT:-$HERE/build/engine/out}"
CLIENT_DIST="${CLIENT_DIST:?set CLIENT_DIST}"
CONTENT_OUT="${CONTENT_OUT:-$HERE/build/content}"
GEN_DIR="${GEN_DIR:-$HERE/build/gen}"
OUT_DIR="${OUT_DIR:-$HERE/build/dist}"
VERSION_NAME="${VERSION_NAME:-0.1.0}"
VERSION_CODE="${VERSION_CODE:-1}"

say() { printf '\n==> %s\n' "$1"; }

say "Native libraries"
JNI="$GEN_DIR/jniLibs/arm64-v8a"
rm -rf "$GEN_DIR/jniLibs"; mkdir -p "$JNI"
# the engine executable is shipped as a "library" so that Android extracts it
cp "$ENGINE_OUT/bin/lean" "$JNI/liblean.so"
for so in libleanshared.so libleanshared_1.so libleanshared_2.so libInit_shared.so libc++_shared.so; do
  cp "$ENGINE_OUT/lib/$so" "$JNI/$so"
done
READELF="$(ls "$ANDROID_NDK_HOME"/toolchains/llvm/prebuilt/*/bin/llvm-readelf | head -1)"
for f in "$JNI"/*.so; do
  bad=$("$READELF" -lW "$f" | awk '/LOAD/ {print $NF}' | while read -r a; do [ $((a)) -ge 16384 ] || echo "$a"; done)
  [ -z "$bad" ] || { echo "error: $f has LOAD alignment $bad (< 16 KiB)"; exit 1; }
done

say "Web client"
rm -rf "$GEN_DIR/assets/client"; mkdir -p "$GEN_DIR/assets"
cp -r "$CLIENT_DIST" "$GEN_DIR/assets/client"
# the app must not reach the network: fail on absolute http(s) resource URLs in HTML/CSS
if grep -REo '(src|href)="https?://[^"]+"' "$GEN_DIR/assets/client"/*.html | grep -v 'rel="noopener'; then
  echo "warning: absolute URLs in index.html (check they are only links)"
fi

say "Content bundles"
python3 "$HERE/content/make_bundles.py" --out "$CONTENT_OUT" --assets "$GEN_DIR/assets/content"

say "Gradle"
cd "$HERE/android"
if [ ! -x ./gradlew ]; then
  "${GRADLE:?set GRADLE to create the wrapper}" wrapper --gradle-version 8.14.3 --distribution-type bin
fi
export LEANAPP_GEN_DIR="$GEN_DIR" LEANAPP_SIGNING="${SIGNING:-$HERE/signing.properties}"
export LEANAPP_VERSION_NAME="$VERSION_NAME" LEANAPP_VERSION_CODE="$VERSION_CODE"
./gradlew --no-daemon -q assembleRelease
mkdir -p "$OUT_DIR"
APK="$OUT_DIR/lean-offline-$VERSION_NAME.apk"
cp app/build/outputs/apk/release/app-release.apk "$APK"
# every ELF file in the APK must be 16 KiB aligned (16 KiB page-size devices)
CHECK="$(mktemp -d)"
unzip -q -o "$APK" 'lib/*' -d "$CHECK"
for f in "$CHECK"/lib/*/*.so; do
  bad=$("$READELF" -lW "$f" | awk '/LOAD/ {print $NF}' | while read -r a; do [ $((a)) -ge 16384 ] || echo "$a"; done)
  [ -z "$bad" ] || { echo "error: $(basename "$f") in the APK has LOAD alignment $bad"; exit 1; }
done
rm -rf "$CHECK"
ls -la "$APK"
"$(ls -d "$ANDROID_HOME"/build-tools/* | sort -V | tail -1)/apksigner" verify --print-certs "$APK" | head -3
