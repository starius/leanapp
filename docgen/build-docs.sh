#!/usr/bin/env bash
#
# The offline Mathlib documentation without Nix (the flake's `docs` does the same): doc-gen4 at
# its pinned revision (nix/sources.json) with docgen/doc-gen4-init.patch, MathJax's npm package
# checked against its pinned hash, then docgen/build_docs.py with the Mathlib of a built game.
#
#   docgen/build-docs.sh
#
# Environment (defaults in parentheses):
#   CONTENT_OUT  content/pack_game.py output                   (build/content)
#   GAMES_SRC    content/build_game.py's --src, with the games built   (build/src)
#   CLIENT_SRC   the lean4game checkout of client/build-client.sh (for JuliaMono)  (required)
#   BUILD_DIR    where doc-gen4 and MathJax go                  (build/docgen)
#   DOCS_OUT     the documentation                              (build/docs)
# Needs elan, git, curl and python3.
set -euo pipefail
HERE="$(cd "$(dirname "$0")/.." && pwd)"
CONTENT_OUT="${CONTENT_OUT:-$HERE/build/content}"
GAMES_SRC="${GAMES_SRC:-$HERE/build/src}"
CLIENT_SRC="${CLIENT_SRC:?set CLIENT_SRC}"
BUILD_DIR="${BUILD_DIR:-$HERE/build/docgen}"
DOCS_OUT="${DOCS_OUT:-$HERE/build/docs}"
pin() { python3 -c "import json,sys; d=json.load(open('$HERE/nix/sources.json'))['docgen']; print(eval(sys.argv[1]))" "$1"; }
REV="$(pin 'd["doc-gen4"]["rev"]')"
MATHJAX_URL="$(pin 'd["mathjax"]["url"]')"
MATHJAX_HASH="$(pin 'd["mathjax"]["hash"]')"
mkdir -p "$BUILD_DIR"

echo "==> doc-gen4 $REV"
DG="$BUILD_DIR/doc-gen4"
[ -d "$DG/.git" ] || git clone -q https://github.com/leanprover/doc-gen4 "$DG"
git -C "$DG" checkout -q --force "$REV"
git -C "$DG" apply "$HERE/docgen/doc-gen4-init.patch"
(cd "$DG" && lake build doc-gen4)
# the toolchain of the libraries (doc-gen4 and the modules script run `lean`)
export PATH="$(cd "$DG" && dirname "$(elan which lean)"):$PATH"

echo "==> MathJax"
MJ="$BUILD_DIR/$(basename "$MATHJAX_URL")"
[ -f "$MJ" ] || curl -sSfL -o "$MJ" "$MATHJAX_URL"
python3 - "$MJ" "$MATHJAX_HASH" <<'EOF'
import base64, hashlib, sys
algo, _, digest = sys.argv[2].partition("-")
if base64.b64encode(hashlib.new(algo, open(sys.argv[1], "rb").read()).digest()).decode() != digest:
    sys.exit(f"{sys.argv[1]}: unexpected hash")
EOF

echo "==> Mathlib's environment"
PKGS="$(ls -d "$GAMES_SRC"/*/.lake/packages/mathlib/.lake/build 2>/dev/null | head -1)"
[ -n "$PKGS" ] || { echo "error: no game with Mathlib built in $GAMES_SRC"; exit 1; }
PKGS="$(dirname "$(dirname "$(dirname "$PKGS")")")"
LP="" ARGS=()
for p in "$PKGS"/*; do
  [ -d "$p/.lake/build/lib/lean" ] || continue
  LP="$LP${LP:+:}$p/.lake/build/lib/lean"
  url="$(git -C "$p" remote get-url origin)"; url="${url%.git}"
  for f in "$p"/.lake/build/lib/lean/*.olean; do
    ARGS+=(--source "$(basename "$f" .olean)=$url/blob/$(git -C "$p" rev-parse HEAD)")
  done
done

echo "==> Documentation"
python3 "$HERE/docgen/build_docs.py" --content "$CONTENT_OUT/tree" --doc-gen4 "$DG/.lake/build/bin/doc-gen4" \
  --lean-path "$LP" "${ARGS[@]}" --mathjax "$MJ" --font "$CLIENT_SRC/client/src/assets/fonts/JuliaMono-Regular.ttf" \
  --work "$BUILD_DIR/work" --out "$DOCS_OUT"
