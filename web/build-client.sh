#!/usr/bin/env bash
# Use a fresh source directory: the Android patches overlap and are not all reentrant.
set -euo pipefail
HERE="$(cd "$(dirname "$0")/.." && pwd)"
CLIENT="${1:?usage: web/build-client.sh NEW_CLIENT_DIR}"
"$HERE/client/build-client.sh" "$CLIENT"
python3 "$HERE/web/patch-client.py" "$CLIENT"
(cd "$CLIENT" && npm run build:client)
