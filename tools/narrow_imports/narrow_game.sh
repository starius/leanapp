#!/usr/bin/env bash
# Writes content/patches/REPO/narrow-imports.patch for a game that imports Mathlib.Tactic (or all
# of Mathlib): its imports become those of Game/MathlibImports.lean, the modules that define what
# the game uses and its tactics (see IMPLEMENTATION.md, "APK size").
#
#   tools/narrow_imports/narrow_game.sh GAME_DIR PATCH
#
# GAME_DIR: the game's git checkout at games.json's commit, with its other patches applied and
# built by Lake (build_game.py's --src), without narrow-imports.patch. Needs elan and python3.
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
GAME=$(cd "$1" && pwd)
PATCH=$(realpath -m "$2")
W=$(mktemp -d)
trap 'rm -rf "$W"' EXIT
cd "$GAME"
[ -f .lake/gamedata/inventory.json ] || { echo "$GAME is not built" >&2; exit 1; }
# every identifier of the game's sources (names its inventory and texts refer to)
find Game -name '*.lean' -print0 | xargs -0 cat Game.lean | python3 -c "
import re, sys
for t in sorted(set(re.findall(r\"[A-Za-z_Ͱ-Ͽ][A-Za-z0-9_'.!?Ͱ-Ͽ₀-₉]*\", sys.stdin.read()))):
    print(t.strip('.'))" > "$W/tokens.txt"
python3 -c "
import json
for t in json.load(open('.lake/gamedata/inventory.json'))['tactics']: print(t['name'])" > "$W/tactics.txt"
lake env lean --run "$HERE/used_modules.lean" Game Game "$W/tokens.txt" | sort > "$W/g-used.txt"
lake env lean --run "$HERE/tactic_modules.lean" Game Game "$W/tactics.txt" > "$W/g-tm.txt"
echo Mathlib.Tactic > "$W/mt.txt"
lake env lean --run "$HERE/closure_of.lean" "$W/mt.txt" | sort > "$W/mt-closure.txt"
{ echo "-- The Lean Offline app: the modules that define what the game uses and its tactics,"
  echo "-- instead of all of Mathlib.Tactic (content/patches/$(basename "$(git remote get-url origin)" .git)/narrow-imports.patch)."
  python3 "$HERE/narrow_set.py" "$W" g "$W/mt-closure.txt" | sed 's/^/import /'; } > Game/MathlibImports.lean
# (a game may have no file of either kind)
{ grep -rlx --include='*.lean' 'import Mathlib\.Tactic' Game || true; } | { grep -v '^Game/MathlibImports.lean$' || true; } \
  | xargs -r sed -i 's/^import Mathlib\.Tactic$/import Game.MathlibImports/'
{ grep -rlE --include='*.lean' '^import Mathlib( *--.*)?$' Game || true; } | { grep -v '^Game/MathlibImports.lean$' || true; } \
  | xargs -r sed -i -E 's/^import Mathlib( *--.*)?$/import Game.MathlibImports/'
git add -N Game/MathlibImports.lean
git diff -- Game > "$PATCH"
echo "$PATCH: $(grep -c '^import' Game/MathlibImports.lean) imports, $(grep -c '^+++ ' "$PATCH") files"
