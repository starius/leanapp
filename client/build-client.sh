#!/usr/bin/env bash
#
# Build the lean4game client for the app: lean4game at the pinned revision with the patches
# of this directory applied.
#
#   client/build-client.sh DIR [--desktop]
#
# DIR is a lean4game source tree at that revision: a git checkout, or `client/lean4game` of a
# release's source archive. If DIR does not exist, lean4game is cloned there. The client is
# written to DIR/client/dist (CLIENT_DIST of scripts/build-apk.sh). The desktop
# wrapper applies its additional source changes before the same final build.
#
# wide-math.patch: display math wider than the text, like Knights and Knaves' truth tables on
# a phone, scrolls sideways as code blocks do, instead of being cut off. Long table
# headings wrap inside their cells so translated payoff and byte tables fit.
# world-layout-dagre.patch: the world map is laid out by dagre (MIT) instead of klay, whose
# klayjs is under EPL-1.0, a license not compatible with the client's GPL-3.0.
# goal-tabs-input.patch: the command input is disabled while another goal than the first is
# shown (a command applies to the first goal), as in the official server's client.
# console-link.patch: the menu's "Lean console" opens the app's Lean console (/console, a screen
# of the app's own, see IMPLEMENTATION.md), since zzzzz-console-back-places.patch with an empty
# session.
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
# tile-groups.patch: the landing page shows each group of the app's catalog (`group` in
# /api/games) as a panel of its own colour under its numbered title, which stays at the top while
# the group's games scroll by, so that players see roughly what a game expects.
# zz-app-texts.patch: the texts about the website (its server, capacity, hosting, contact)
# become texts about the app; an About page lists every part of the app with its authors, link
# and license (/api/credits), and each game's page and Game Info say who made the game, link the
# original and name its translators. Named to apply after the feature patches, as it edits
# the translations.
# zz-mobile-only.patch: no settings page; the mobile layout in the light theme, the locked
# inventory items shown, languages by their codes (no flags, whose images were loaded from the
# web); a game's cover whole, in its own proportions, and its short description whole.
# import-after-restart.patch: when Android ended the app while its file picker was shown, the
# restarted app hands the picked file to the game's import popup (MainActivity.offerPickedFile).
# intro-code-blocks.patch: an introduction or conclusion is split into chat messages at blank
# lines, but no longer inside a code block, whose parts showed as separate messages of raw text.
# step-scroll.patch: tapping inside a proof step (e.g. to copy a hypothesis) selects the step;
# the panel tapped in no longer jumps to the step's start, only the other panel follows.
# zz-progress-export-import.patch: the menu's Download and Upload are "Export progress" and
# "Import progress" (and so in every text that names them, in all languages): nothing leaves
# the phone or comes from the web.
# zz-progress-games.patch: Export progress and Import progress are popups on every page: export
# the chosen games (those with progress) to one file, import the chosen games of a file; both say
# which games, with their worlds and levels, were exported or imported, or why not
# (MainActivity reports how saving ended). A file of one game goes to the game whose worlds and
# levels it fits; if several fit, the player chooses.
# zz-single-katex.patch: rehype-katex renders math with the client's KaTeX (0.19.1, an npm
# override), whose stylesheet the client loads; with its own KaTeX 0.16 the classes that 0.19
# renamed (`hline`, now `katex-hline`, and the over- and underlines) had no style, and the
# horizontal lines of tables were missing. Named to apply after zz-mobile-only.patch, which
# also changes package-lock.json.
# zzzz-progress-whole-app.patch: the reading course is one of the games in Export progress and
# Import progress (its settings open them with ?progress=export or import), and an import is
# merged with the progress on the device unless the player turns that off. After
# zz-progress-games.patch, whose popups it changes.
# zzzzz-console-back-places.patch: a level opens in the Lean console with its imports, the code
# before it and the proof so far (/console-levels, content/console_levels.py); the console's
# sessions are part of Export progress and Import progress; the phone's Back closes what is open
# or goes one level up (window.leanOfflineBack, Back.kt); the list of games keeps its place.
# The patches apply in the order of their names.
set -euo pipefail

REV=558cbc336809fe0e95a8382e67440fbe23420cbc
HERE="$(cd "$(dirname "$0")" && pwd)"
DIR="${1:?usage: client/build-client.sh DIR [--desktop]}"
if [[ $# -gt 2 || -n "${2:-}" && "${2:-}" != --desktop ]]; then
  echo "usage: client/build-client.sh DIR [--desktop]" >&2
  exit 2
fi

if [ ! -e "$DIR" ]; then
  git clone -q https://github.com/leanprover-community/lean4game "$DIR"
  git -C "$DIR" checkout -q "$REV"
fi
if [ -d "$DIR/.git" ] && [ "$(git -C "$DIR" rev-parse HEAD)" != "$REV" ]; then
  echo "error: $DIR is not at $REV" >&2
  exit 1
fi
# A release source archive can be unpacked inside another checkout. Otherwise
# git apply uses that parent checkout and silently skips paths outside DIR.
export GIT_CEILING_DIRECTORIES="$(cd "$DIR/.." && pwd -P)"
for p in "$HERE"/*.patch; do
  if git -C "$DIR" apply --check "$p" 2>/dev/null; then
    git -C "$DIR" apply "$p"
  elif ! git -C "$DIR" apply --check -R "$p" 2>/dev/null; then  # not already applied
    echo "error: $(basename "$p") does not apply to $DIR" >&2
    exit 1
  fi
done
if [[ "${2:-}" == --desktop ]]; then
  python3 "$HERE/../web/patch-client.py" "$DIR"
fi
cd "$DIR"
npm ci --no-audit --no-fund
npm run build:client
python3 "$HERE/../reading/build.py" --out client/dist/reading
