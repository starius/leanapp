#!/usr/bin/env bash
#
# Build the Lean console's page (this directory, the app's own code) into OUT: index.html,
# console.css, and console.js, which is src/ bundled by esbuild with @leanprover/unicode-input
# (vscode-lean4's Unicode abbreviations, Apache-2.0), sessions.js for the app's other pages, plus
# that package's license and a NOTICE.
#
#   console/build-console.sh CLIENT_DIR OUT
#
# CLIENT_DIR is the lean4game source tree of client/build-client.sh, after its `npm ci`: its
# node_modules provide esbuild and @leanprover/unicode-input at the versions of the client's
# package-lock.json.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
CLIENT_DIR="$(cd "${1:?usage: console/build-console.sh CLIENT_DIR OUT}" && pwd)"
OUT="${2:?usage: console/build-console.sh CLIENT_DIR OUT}"
PKG="$CLIENT_DIR/node_modules/@leanprover/unicode-input"
[ -f "$PKG/package.json" ] || { echo "error: no @leanprover/unicode-input in $CLIENT_DIR/node_modules" >&2; exit 1; }

# inside the client's tree, so that the imports resolve to its node_modules
WORK="$CLIENT_DIR/.lean-offline-console"
rm -rf "$WORK"
cp -r "$HERE/src" "$WORK"
chmod -R u+w "$WORK"
mkdir -p "$OUT"
# (its launcher: a script, or esbuild itself once its install script ran)
"$CLIENT_DIR/node_modules/.bin/esbuild" "$WORK/main.js" --bundle --format=iife \
  --target=es2020 --minify --legal-comments=eof --charset=utf8 --outfile="$OUT/console.js"
rm -rf "$WORK"
cp "$HERE/index.html" "$HERE/console.css" "$OUT/"
# also a module of its own: the client and the course use it at /console-sessions.js
cp "$HERE/src/sessions.js" "$OUT/sessions.js"
cp "$PKG/LICENSE" "$OUT/LICENSE-unicode-input.txt"
VERSION="$(node -p "require('$PKG/package.json').version")"
cat > "$OUT/NOTICE.txt" <<NOTICE
The Lean console's page of Lean Offline: the app's own code (MIT License), bundled in console.js
with @leanprover/unicode-input $VERSION (from vscode-lean4, https://github.com/leanprover/vscode-lean4;
Apache License 2.0, LICENSE-unicode-input.txt).
NOTICE
