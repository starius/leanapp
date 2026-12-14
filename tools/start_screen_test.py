#!/usr/bin/env python3
"""The first start after an update that changed bundles (Preparing.kt):

  start_screen_test.py OLD.apk NEW.apk   (NEW a test build; English on the device)

OLD is installed with four games opened, then updated to NEW, whose first start deletes the
changed bundles' files and unpacks the new ones, slowed down as on an old phone (test hooks
duringRemoval, beforePromote). The preparing screen must show within 3 s, saying that the
previous version's libraries are being removed, then the unpacking's progress; a later start
with nothing to prepare shows no such screen."""
import json, os, re, shlex, subprocess, sys, time
import xml.etree.ElementTree as ET
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from device_test import DevTools, adb, PKG
S = "127.0.0.1:5555"
old, new = sys.argv[1:3]
HOOKS = f"/data/data/{PKG}/files/test-hooks.json"
GAMES = ["hhu-adam/robo", "djvelleman/stg4", "trequetrum/lean4game-logic", "leanprover-community/nng4"]
fails = []

def check(ok, what):
    print(("ok   " if ok else "FAIL ") + what)
    if not ok:
        fails.append(what)

def sh(cmd):
    return adb(S, "shell", f"su 0 sh -c {shlex.quote(cmd)}")

def texts():
    adb(S, "shell", "uiautomator", "dump", "/sdcard/ui.xml", check=False)
    try:
        return [n.get("text") for n in ET.fromstring(adb(S, "shell", "cat", "/sdcard/ui.xml")).iter("node") if n.get("text")]
    except ET.ParseError:
        return []

def devtools(timeout=600):
    end = time.time() + timeout
    while time.time() < end:
        try:
            dt = DevTools(S)
            if dt.eval("document.readyState") == "complete":
                return dt
        except Exception:
            pass
        time.sleep(3)
    raise SystemExit("no page")

adb(S, "uninstall", PKG, check=False)
print(adb(S, "install", old).strip().splitlines()[-1])
adb(S, "shell", "am", "start", "-n", f"{PKG}/.MainActivity")
dt = devtools()
for g in GAMES:
    dt.eval(f"location.href = '/g/{g}'; true")
    time.sleep(10)
    dt = devtools()
time.sleep(30)
adb(S, "shell", "am", "force-stop", PKG)
print(adb(S, "install", "-r", new).strip().splitlines()[-1])
sh(f"d=/data/data/{PKG}; u=$(stat -c %u $d); echo '{json.dumps({'duringRemoval': 1000, 'beforePromote': 1500})}' > {HOOKS} "
   f"&& chown $u:$u {HOOKS} && chmod 644 {HOOKS}; restorecon {HOOKS} 2>/dev/null; true")
print("hooks:", sh(f"cat {HOOKS}").strip())
texts()  # uiautomator's first dump is slow
adb(S, "logcat", "-c")
t0 = time.time()
adb(S, "shell", "am", "start", "-n", f"{PKG}/.MainActivity")
time.sleep(0.5)
with open("start-screen-0.5s.png", "wb") as f:
    f.write(subprocess.run(["adb", "-s", S, "exec-out", "screencap", "-p"], capture_output=True).stdout)
seen = []
while time.time() - t0 < 60:
    t = texts()
    seen.append((round(time.time() - t0, 1), t))
    print(f"  {seen[-1][0]:5.1f}s {t[:4]}")
    if not t and len(seen) > 3 and any("of" in " ".join(x) for _, x in seen):
        break
    if any("/g/" in x or "Natural" in x for x in t):
        break
removing = [s for s, t in seen if "Removing the libraries of the previous version…" in t]
title = [s for s, t in seen if "Preparing the Lean libraries…" in t]
unpack = [s for s, t in seen if any(re.match(r"[\d.]+ [kMG]?B of [\d.]+ [kMG]?B", x) for x in t)]
check(bool(title) and title[0] < 3, f"the preparing screen shows within 3 s (at {title[:1]})")
check(bool(removing), f"it says that the previous version's libraries are being removed ({len(removing)} samples)")
check(bool(unpack) and bool(removing) and unpack[0] > removing[-1], f"then the unpacking's progress (at {unpack[:1]})")
check(not any("Removing the libraries of the previous version…" in t and any(re.match(r"[\d.]+ [kMG]?B of ", x) for x in t) for _, t in seen),
      "the unpacking's progress replaces the removal's text")
log = adb(S, "logcat", "-d", "-v", "time", "-s", "LeanContent:*")
print("\n".join(l for l in log.splitlines() if "removing" in l or "installing" in l))
sh(f"rm -f {HOOKS}")
devtools(120)
# a start with nothing to prepare: no preparing screen
adb(S, "shell", "am", "force-stop", PKG)
t0 = time.time()
adb(S, "shell", "am", "start", "-n", f"{PKG}/.MainActivity")
later = []
while time.time() - t0 < 6:
    later += texts()
check(not any("Preparing" in x for x in later), "a normal start shows no preparing screen")
print("FAILURES:" if fails else "ALL OK", *fails, sep="\n  ")
