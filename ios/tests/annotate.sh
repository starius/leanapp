#!/usr/bin/env bash
# For the GitHub workflow: shows the errors in a log as an annotation of the run. The run's page
# and GitHub's API show annotations to everyone, but logs only to people who are logged in.
#
#   annotate.sh TITLE LOG
set -euo pipefail
[ -f "$2" ] || { echo "::error title=$1::there is no $2"; exit 0; }
# the errors, and how the log ends
text=$(grep -nE -A6 'error:|FAILED|Undefined symbols|^ld: |> ld: |cannot download|No space left' "$2" | head -c 9000 || true)
text="$text
...
$(tail -n 25 "$2" | tail -c 5000)"
text=${text//'%'/%25}
text=${text//$'\r'/}
text=${text//$'\n'/%0A}
echo "::error title=$1::$text"
