#!/usr/bin/env bash
#
# Put the APK's generated inputs into GEN_DIR (android/app/build.gradle.kts reads them from
# LEANAPP_GEN_DIR): the engine as native libraries, the web client, the Lean console's page, the
# offline Mathlib documentation, the content bundles, and the About page's credits with the license
# notices.
#
#   scripts/apk-inputs.sh
#
# Environment:
#   ENGINE_OUT   engine/build-lean-android.sh output        (build/engine/out)
#   CLIENT_DIST  built lean4game client (`dist` folder)      (required)
#   CONSOLE_DIST the Lean console's page (console/build-console.sh output)  (required)
#   CONTENT_OUT  content/pack_game.py output                 (build/content)
#   DOCS_OUT     docgen/build_docs.py output                 (build/docs)
#   CREDITS_OUT  credits/make_credits.py output: credits.json, notices.txt  (build/credits)
#   GEN_DIR      where to put them                           (build/gen)
#   ANDROID_NDK_HOME (its llvm-readelf checks the libraries)
set -euo pipefail
HERE="$(cd "$(dirname "$0")/.." && pwd)"
ENGINE_OUT="${ENGINE_OUT:-$HERE/build/engine/out}"
CLIENT_DIST="${CLIENT_DIST:?set CLIENT_DIST}"
CONSOLE_DIST="${CONSOLE_DIST:?set CONSOLE_DIST}"
CONTENT_OUT="${CONTENT_OUT:-$HERE/build/content}"
DOCS_OUT="${DOCS_OUT:-$HERE/build/docs}"
CREDITS_OUT="${CREDITS_OUT:-$HERE/build/credits}"
GEN_DIR="${GEN_DIR:-$HERE/build/gen}"
READELF="$(ls "${ANDROID_NDK_HOME:?set ANDROID_NDK_HOME}"/toolchains/llvm/prebuilt/*/bin/llvm-readelf | head -1)"

say() { printf '\n==> %s\n' "$1"; }

say "Native libraries"
JNI="$GEN_DIR/jniLibs/arm64-v8a"
rm -rf "$GEN_DIR/jniLibs"; mkdir -p "$JNI"
# the engine executable is shipped as a "library" so that Android extracts it
cp "$ENGINE_OUT/bin/lean" "$JNI/liblean.so"
for so in libleanshared.so libleanshared_1.so libleanshared_2.so libInit_shared.so libc++_shared.so; do
  cp "$ENGINE_OUT/lib/$so" "$JNI/$so"
done
chmod u+w "$JNI"/*
for f in "$JNI"/*.so; do
  bad=$("$READELF" -lW "$f" | awk '/LOAD/ {print $NF}' | while read -r a; do [ $((a)) -ge 16384 ] || echo "$a"; done)
  [ -z "$bad" ] || { echo "error: $f has LOAD alignment $bad (< 16 KiB)"; exit 1; }
done

say "Web client"
rm -rf "$GEN_DIR/assets/client"; mkdir -p "$GEN_DIR/assets"
cp -r "$CLIENT_DIST" "$GEN_DIR/assets/client"
chmod -R u+w "$GEN_DIR/assets/client"
# the app must not reach the network: fail on absolute http(s) resource URLs in HTML/CSS
if grep -REo '(src|href)="https?://[^"]+"' "$GEN_DIR/assets/client"/*.html | grep -v 'rel="noopener'; then
  echo "warning: absolute URLs in index.html (check they are only links)"
fi

say "Lean console"
[ -f "$CONSOLE_DIST/console.js" ] || { echo "error: no console.js in $CONSOLE_DIST (console/build-console.sh)"; exit 1; }
rm -rf "$GEN_DIR/assets/console"
cp -r "$CONSOLE_DIST" "$GEN_DIR/assets/console"
chmod -R u+w "$GEN_DIR/assets/console"
# what the course and the games' levels need to open their code in the console: the module with its
# sessions, and the code of the levels
[ -f "$CONSOLE_DIST/sessions.js" ] || { echo "error: no sessions.js in $CONSOLE_DIST"; exit 1; }
mv "$GEN_DIR/assets/console/sessions.js" "$GEN_DIR/assets/client/console-sessions.js"
python3 "$HERE/content/console_levels.py" "$CONTENT_OUT" "$GEN_DIR/assets/client/console-levels"

say "Offline Mathlib documentation"
[ -f "$DOCS_OUT/offline-docs.json" ] || { echo "error: no documentation in $DOCS_OUT (docgen/build_docs.py)"; exit 1; }
rm -rf "$GEN_DIR/assets/docs"
cp -r "$DOCS_OUT" "$GEN_DIR/assets/docs"
chmod -R u+w "$GEN_DIR/assets/docs"

say "JuliaMono: one copy, the documentation's"
# the client's copy is the same file under a hashed name; its stylesheet is the only file that
# names it, and now loads it from /__app/JuliaMono-Regular.ttf (MainActivity serves the docs' copy)
DOCS_FONT="$GEN_DIR/assets/docs/fonts/JuliaMono-Regular.ttf"
mapfile -t fonts < <(find "$GEN_DIR/assets/client" -name 'JuliaMono-Regular*.ttf')
[ "${#fonts[@]}" -eq 1 ] || { echo "error: ${#fonts[@]} JuliaMono files in the client"; exit 1; }
cmp -s "${fonts[0]}" "$DOCS_FONT" || { echo "error: the client's JuliaMono differs from $DOCS_FONT"; exit 1; }
font="$(basename "${fonts[0]}")"
mapfile -t users < <(grep -rlF "$font" "$GEN_DIR/assets/client")
[ "${#users[@]}" -eq 1 ] && [[ "${users[0]}" == *.css ]] \
  || { echo "error: $font is named by ${users[*]:-nothing}, not by one stylesheet"; exit 1; }
[ "$(grep -oF "url(/assets/$font)" "${users[0]}" | wc -l)" -ge 1 ] \
  && [ "$(grep -oF "$font" "${users[0]}" | wc -l)" -eq "$(grep -oF "url(/assets/$font)" "${users[0]}" | wc -l)" ] \
  || { echo "error: ${users[0]} names $font other than as url(/assets/$font)"; exit 1; }
sed -i "s|url(/assets/$font)|url(/__app/JuliaMono-Regular.ttf)|g" "${users[0]}"
rm "${fonts[0]}"

say "Credits and license notices"
for f in credits.json notices.txt; do
  [ -f "$CREDITS_OUT/$f" ] || { echo "error: no $f in $CREDITS_OUT (credits/make_credits.py)"; exit 1; }
  cp "$CREDITS_OUT/$f" "$GEN_DIR/assets/$f"
  chmod u+w "$GEN_DIR/assets/$f"
done

say "Content bundles"
python3 "$HERE/content/make_bundles.py" --out "$CONTENT_OUT" --assets "$GEN_DIR/assets/content"
