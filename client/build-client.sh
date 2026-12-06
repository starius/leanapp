#!/usr/bin/env bash
#
# Build the lean4game client for the app: lean4game at the pinned revision with the patches
# of this directory applied.
#
#   client/build-client.sh DIR
#
# DIR is a lean4game source tree at that revision: a git checkout, or `client/lean4game` of a
# release's source archive. If DIR does not exist, lean4game is cloned there. The client is
# written to DIR/client/dist (CLIENT_DIST of scripts/build-apk.sh).
#
# world-layout-dagre.patch: the world map is laid out by dagre (MIT) instead of klay, whose
# klayjs is under EPL-1.0, a license not compatible with the client's GPL-3.0.
# goal-tabs-input.patch: the command input is disabled while another goal than the first is
# shown (a command applies to the first goal), as in the official server's client.
# console-link.patch: the menu's "Lean console" opens the app's Lean console (/console, a screen
# of the app's own, see IMPLEMENTATION.md).
# display-intermediate-goals.patch: lean4game's later commit d49ed9a3 (the message after a
# command that solves a goal).
# inventory-same-names.patch: inventory items that share a display name are shown by their
# full names.
# lean-errors.patch: a failed request shows the server's explanation; a Lean instance that is
# gone (404) is started again without showing an error; a button checks again or starts Lean
# again (also after the app stopped starting it, see LeanServer.start).
# level-loading.patch: while Lean loads a level, its introduction and its statement as Lean code
# are shown, and the disabled input says what Lean is doing.
# markdown-fence.patch: a code block closed by a fence followed by punctuation ("```.") ends
# there (tools/fence_scan.mjs lists the texts this changes).
# prepare-levels.patch: the app's server is asked to load a world's first level while its
# introduction is read, and the next level once a level's result is there.
# tile-groups.patch: the landing page shows a heading before the first game of each group of the
# app's catalog (`group` in /api/games), so that players see roughly what a game expects.
# The patches apply in the order of their names.
set -euo pipefail

REV=558cbc336809fe0e95a8382e67440fbe23420cbc
HERE="$(cd "$(dirname "$0")" && pwd)"
DIR="${1:?usage: client/build-client.sh DIR}"

if [ ! -e "$DIR" ]; then
  git clone -q https://github.com/leanprover-community/lean4game "$DIR"
  git -C "$DIR" checkout -q "$REV"
fi
if [ -d "$DIR/.git" ] && [ "$(git -C "$DIR" rev-parse HEAD)" != "$REV" ]; then
  echo "error: $DIR is not at $REV" >&2
  exit 1
fi
for p in "$HERE"/*.patch; do
  if git -C "$DIR" apply --check "$p" 2>/dev/null; then
    git -C "$DIR" apply "$p"
  elif ! git -C "$DIR" apply --check -R "$p" 2>/dev/null; then  # not already applied
    echo "error: $(basename "$p") does not apply to $DIR" >&2
    exit 1
  fi
done
cd "$DIR"
npm ci --no-audit --no-fund
npm run build:client
