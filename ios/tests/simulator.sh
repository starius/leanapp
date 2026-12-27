#!/usr/bin/env bash
# Runs the app in the iPhone simulator of this Mac's Xcode and walks through its pages (pages.js).
#
#   nix build .#ios-simulator && ios/tests/simulator.sh result/LeanOffline.app OUT
#
# OUT gets the app's log, screenshots and, if it crashed, the crash report.
set -euo pipefail
app=$1
out=$2
here=$(cd "$(dirname "$0")" && pwd)
id=app.leanoffline
mkdir -p "$out"

device=$(xcrun simctl list devices available --json | python3 -c '
import json, sys
runtimes = json.load(sys.stdin)["devices"]
found = []
for runtime, devices in runtimes.items():
    if ".iOS-" in runtime:
        version = [int(n) for n in runtime.split(".iOS-")[1].split("-")]
        found += [(version, d["name"], d["udid"]) for d in devices if d["name"].startswith("iPhone")]
if not found:
    sys.exit("Xcode has no iPhone simulator: Settings > Components")
version, name, udid = max(found)
print("simulator:", name, "iOS", ".".join(map(str, version)), file=sys.stderr)
print(udid)')
xcrun simctl boot "$device" 2>/dev/null || true
xcrun simctl bootstatus "$device" -b

work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cp -R "$app" "$work/LeanOffline.app"
chmod -R u+w "$work/LeanOffline.app"
codesign --force --sign - "$work/LeanOffline.app"
xcrun simctl uninstall "$device" $id 2>/dev/null || true
xcrun simctl install "$device" "$work/LeanOffline.app"

begin=$(date +%s)
SIMCTL_CHILD_LEAN_OFFLINE_SELFTEST=$here/pages.js xcrun simctl launch "$device" $id
log=$(xcrun simctl get_app_container "$device" $id data)/Documents/log.txt
result=1
shots=0
while true; do
  sleep 0.3
  if [ -f "$log" ]; then
    names=$(grep -o 'SCREENSHOT .*' "$log" | cut -d' ' -f2 || true)
    count=$(printf '%s' "$names" | grep -c . || true)
    if [ "$count" -gt "$shots" ]; then
      shots=$count
      xcrun simctl io "$device" screenshot "$out/$(printf '%s\n' "$names" | tail -1).png" 2>/dev/null || true
    fi
    if grep -q 'SELF-TEST PASSED' "$log"; then result=0; break; fi
    if grep -q 'SELF-TEST FAILED' "$log"; then break; fi
  fi
  # not through a pipe: grep -q ends at the first match, and the broken pipe would count as a failure
  running=$(xcrun simctl spawn "$device" launchctl list || true)
  if [[ $running != *"$id"* ]]; then echo "the app has ended"; sleep 10; break; fi
  if [ $(($(date +%s) - begin)) -gt 1200 ]; then echo "no result in 20 minutes"; break; fi
done
xcrun simctl io "$device" screenshot "$out/last.png" 2>/dev/null || true
cp "$log" "$out/log.txt" || true
find ~/Library/Logs/DiagnosticReports -name 'LeanOffline*' -newermt "@$begin" -exec cp {} "$out/" \; 2>/dev/null || true
xcrun simctl terminate "$device" $id 2>/dev/null || true
tail -n 60 "$out/log.txt" || true
exit $result
