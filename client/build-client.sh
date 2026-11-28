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
# display-intermediate-goals.patch: lean4game's later commit d49ed9a3 (the message after a
# command that solves a goal).
# inventory-same-names.patch: inventory items that share a display name are shown by their
# full names.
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
