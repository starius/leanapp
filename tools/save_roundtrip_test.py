#!/usr/bin/env python3
"""Save export -> import round trip through the game UI and Android's document pickers.

Expects the app installed with progress in the game (e.g. after ui_test.py completed NNG
level 1).   save_roundtrip_test.py [OWNER/REPO]   (default leanprover-community/nng4)
  1. menu "Download" -> system save dialog -> Save (file lands in the picker's folder)
  2. the game's progress is wiped in localStorage (other games' progress stays)
  3. menu "Upload" -> file input -> system open dialog -> pick the file -> "Load selected file"
  4. the progress of all games must equal the one before the export
"""
import json, re, subprocess, sys, time
import xml.etree.ElementTree as ET
sys.path.insert(0, ".")
from device_test import DevTools, adb, PKG

S = "127.0.0.1:5555"
GAME = sys.argv[1] if len(sys.argv) > 1 else "leanprover-community/nng4"


def shot(name):
    with open(f"shots/{name}.png", "wb") as f:
        f.write(subprocess.run(["adb", "-s", S, "exec-out", "screencap", "-p"],
                               stdin=subprocess.DEVNULL, capture_output=True).stdout)


def ui_nodes():
    adb(S, "shell", "uiautomator", "dump", "/sdcard/ui.xml")
    root = ET.fromstring(adb(S, "shell", "cat", "/sdcard/ui.xml"))
    return list(root.iter("node"))


def tap_node(pred, what, tries=10):
    for _ in range(tries):
        for n in ui_nodes():
            if pred(n):
                x1, y1, x2, y2 = map(int, re.findall(r"\d+", n.get("bounds")))
                adb(S, "shell", "input", "tap", str((x1 + x2) // 2), str((y1 + y2) // 2))
                return n
        time.sleep(1.5)
    shot("fail-" + what)
    raise SystemExit(f"could not find {what}")


CLICK = """(label => { const b = [...document.querySelectorAll('button, a, [role=menuitem]')]
  .find(e => (e.innerText && e.innerText.trim() === label) || e.title === label); if (!b) return 'missing ' + label; b.click(); return 'ok' })"""

adb(S, "shell", "am", "start", "-n", f"{PKG}/.MainActivity")
time.sleep(4)
dt = DevTools(S)
dt.eval(f"location.href='/g/{GAME}'; true")
time.sleep(6)
dt = DevTools(S)
before = dt.eval("localStorage.getItem('game_progress')")
print("progress before:", (before or "")[:200])
assert before and GAME.split("/")[1] in before.lower(), "no progress in the game to export"

# 1. export
print("menu:", dt.eval("(() => { const b = document.querySelector('[title=\"Open menu\"]'); b && b.click(); return !!b })()"))
time.sleep(1)
print("download:", dt.eval(CLICK + "('Download')"))
time.sleep(3)
shot("10-save-dialog")
tap_node(lambda n: n.get("text", "").upper() == "SAVE" and n.get("clickable") == "true", "save button")
time.sleep(3)
fname = None
print("returned to app:", PKG in adb(S, "shell", "dumpsys", "activity", "activities").split("topResumedActivity")[1][:200])

# 2. wipe
dt = DevTools(S)
dt.eval(f"""(() => {{ const p = JSON.parse(localStorage.getItem('game_progress')); delete p.games['g/{GAME}'];
  localStorage.setItem('game_progress', JSON.stringify(p)); location.reload(); return true }})()""")
time.sleep(6)
dt = DevTools(S)
print("progress after wipe:", dt.eval("localStorage.getItem('game_progress')"))

# 3. import
dt.eval("(() => { const b = document.querySelector('[title=\"Open menu\"]'); b && b.click(); return !!b })()")
time.sleep(1)
print("upload:", dt.eval(CLICK + "('Upload')"))
time.sleep(2)
print("file input:", dt.eval("(() => { const i = document.querySelector('input[type=file]'); if (!i) return 'none'; i.click(); return 'clicked' })()"))
time.sleep(3)
shot("11-open-dialog")
picked = tap_node(lambda n: n.get("text", "").startswith("leangame-" + GAME.replace("/", "-")), "saved file")
print("picked:", picked.get("text"))
time.sleep(3)
dt = DevTools(S)
print("load:", dt.eval(CLICK + "('Load selected file')"))
time.sleep(2)
shot("12-after-import")
after = dt.eval("localStorage.getItem('game_progress')")
same = json.loads(after) == json.loads(before) if after else False
print("progress restored identical:", same)
if not same:
    print("after:", (after or "")[:400])
    sys.exit(1)
