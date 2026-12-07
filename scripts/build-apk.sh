#!/usr/bin/env bash
#
# Assemble the APK from the built engine, web client, console page, documentation, content and
# credits
# (without Nix; the flake does the same with scripts/apk-inputs.sh and scripts/check-apk.sh, see
# BUILDING.md).
#
#   scripts/build-apk.sh
#
# Environment (defaults in parentheses):
#   ENGINE_OUT   engine/build-lean-android.sh output        (build/engine/out)
#   CLIENT_DIST  built lean4game client (`dist` folder)      (required)
#   CONSOLE_DIST the Lean console's page (console/build-console.sh output)  (required)
#   CONTENT_OUT  content/pack_game.py output                 (build/content)
#   DOCS_OUT     docgen/build_docs.py output                 (build/docs)
#   CREDITS_OUT  credits/make_credits.py output              (build/credits)
#   GEN_DIR      generated APK inputs                        (build/gen)
#   SIGNING      signing properties file                     (signing.properties; without it the
#                APK is unsigned)
#   VERSION_NAME / VERSION_CODE                              (android/version.properties)
#   ANDROID_HOME, ANDROID_NDK_HOME, GRADLE (a gradle binary, only to create the wrapper)
set -euo pipefail
HERE="$(cd "$(dirname "$0")/.." && pwd)"
export GEN_DIR="${GEN_DIR:-$HERE/build/gen}"
OUT_DIR="${OUT_DIR:-$HERE/build/dist}"
prop() { sed -n "s/^$1=//p" "$HERE/android/version.properties"; }
VERSION_NAME="${VERSION_NAME:-$(prop versionName)}"
VERSION_CODE="${VERSION_CODE:-$(prop versionCode)}"

"$HERE/scripts/apk-inputs.sh"

printf '\n==> %s\n' "Gradle"
cd "$HERE/android"
if [ ! -x ./gradlew ]; then
  "${GRADLE:?set GRADLE to create the wrapper}" wrapper --gradle-version 8.14.3 --distribution-type bin
fi
export LEANAPP_GEN_DIR="$GEN_DIR" LEANAPP_SIGNING="${SIGNING:-$HERE/signing.properties}"
export LEANAPP_VERSION_NAME="$VERSION_NAME" LEANAPP_VERSION_CODE="$VERSION_CODE"
./gradlew --no-daemon -q assembleRelease
mkdir -p "$OUT_DIR"
if [ -f app/build/outputs/apk/release/app-release.apk ]; then
  APK="$OUT_DIR/lean-offline-$VERSION_NAME.apk"
  cp app/build/outputs/apk/release/app-release.apk "$APK"
  SIGNED=1 "$HERE/scripts/check-apk.sh" "$APK"
else
  APK="$OUT_DIR/lean-offline-$VERSION_NAME-unsigned.apk"
  cp app/build/outputs/apk/release/app-release-unsigned.apk "$APK"
  "$HERE/scripts/check-apk.sh" "$APK"
fi
