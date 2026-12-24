#!/usr/bin/env bash
# Use a fresh source directory: the Android patches overlap and are not all reentrant.
set -euo pipefail
HERE="$(cd "$(dirname "$0")/.." && pwd)"
CLIENT="${1:?usage: web/build-client.sh NEW_CLIENT_DIR}"
# Vite empties client/dist. Apply both sets of patches before it runs, then
# install the reader just once, exactly as for the Android client.
"$HERE/client/build-client.sh" "$CLIENT" --desktop
