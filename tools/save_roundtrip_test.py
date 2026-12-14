#!/usr/bin/env python3
"""Save export -> import round trip through the game UI and Android's document pickers.

Expects the app installed with progress in the game (e.g. after ui_test.py completed NNG
level 1).   save_roundtrip_test.py [OWNER/REPO] [kill]   (default leanprover-community/nng4)
  1. menu "Export progress" -> system save dialog -> Save (file lands in the picker's folder)
  2. the game's progress is wiped in localStorage (other games' progress stays)
  3. menu "Import progress" -> file input -> system open dialog -> pick the file -> "Import selected file"
  4. the progress of all games must equal the one before the export
With `kill`, the app is ended (`am kill`, as Android's low-memory killer does) while each
dialog is shown: the export must still be saved, and the restarted app's import popup opens
with the picked file.
With `slow` (a test build): export A is saved slowly (test hook `slowExport`), export B's dialog
is opened meanwhile, and the app is ended there once A is written; both files must hold the
game's progress (A's write must not remove what B keeps for this case).
"""
import json, re, subprocess, sys, time
import xml.etree.ElementTree as ET
sys.path.insert(0, ".")
from device_test import DevTools, adb, PKG

S = "127.0.0.1:5555"
ARGS = [a for a in sys.argv[1:] if a not in ("kill", "slow")]
KILL = "kill" in sys.argv[1:]
SLOW = "slow" in sys.argv[1:]
HOOKS = f"/data/data/{PKG}/files/test-hooks.json"


def root(cmd):
    return subprocess.run(["sudo", "docker", "exec", "redroid", "sh", "-c", cmd], capture_output=True, text=True).stdout


def set_hooks(hooks):
    """Test hooks for the next app start (as multigame_test.py's); None removes them."""
    if hooks is None:
        root(f"rm -f {HOOKS}")
    else:
        root(f"d=/data/data/{PKG}; u=$(stat -c %u $d); mkdir -p $d/files && echo '{json.dumps(hooks)}' > {HOOKS} "
             f"&& chown $u:$u $d/files {HOOKS} && chmod 644 {HOOKS}; restorecon -R $d/files 2>/dev/null")
GAME = ARGS[0] if ARGS else "leanprover-community/nng4"


def kill_app():
    """Ends the app in the background, as Android does when it needs the memory."""
    pid = adb(S, "shell", "pidof", PKG, check=False).strip()
    adb(S, "shell", "am", "kill", PKG)
    time.sleep(2)
    after = adb(S, "shell", "pidof", PKG, check=False).strip()
    print(f"killed the app while the dialog was shown: pid {pid} -> {after or 'none'}")
    if not pid or after:
        sys.exit("the app was not ended")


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

if SLOW:
    adb(S, "shell", "am", "force-stop", PKG)
    set_hooks({"slowExport": "6000"})
adb(S, "shell", "am", "start", "-n", f"{PKG}/.MainActivity")
time.sleep(4)
dt = DevTools(S)
dt.eval(f"location.href='/g/{GAME}'; true")
time.sleep(6)
dt = DevTools(S)
before = dt.eval("localStorage.getItem('game_progress')")
print("progress before:", (before or "")[:200])
assert before and GAME.split("/")[1] in before.lower(), "no progress in the game to export"

def export_dialog(dt):
    print("menu:", dt.eval("(() => { const b = document.querySelector('[title=\"Open menu\"]'); b && b.click(); return !!b })()"))
    time.sleep(1)
    print("export:", dt.eval(CLICK + "('Export progress')"))
    time.sleep(3)


def newest_exports(n):
    names = [l for l in adb(S, "shell", "ls", "-t", "/sdcard/Download/").splitlines()
             if l.startswith("leangame-" + GAME.replace("/", "-"))]
    return [(f, adb(S, "shell", f"cat '/sdcard/Download/{f}'")) for f in names[:n]]


if SLOW:
    game = json.loads(before)["games"][f"g/{GAME}"]
    export_dialog(dt)
    tap_node(lambda n: n.get("text", "").upper() == "SAVE" and n.get("clickable") == "true", "save button A")
    t0 = time.time()
    time.sleep(2)
    export_dialog(DevTools(S))  # B, while A is still being written (6 s)
    time.sleep(max(0, t0 + 9 - time.time()))  # A written, B's dialog still shown
    kill_app()
    tap_node(lambda n: n.get("text", "").upper() == "SAVE" and n.get("clickable") == "true", "save button B")
    time.sleep(12)
    set_hooks(None)
    files = newest_exports(2)
    for f, text in files:
        ok = bool(text.strip()) and json.loads(text) == game
        print(f"{f}: {len(text)} characters, the game's progress: {ok}")
        if not ok:
            sys.exit(1)
    sys.exit(0 if len(files) == 2 else "fewer than two exports")

# 1. export
print("menu:", dt.eval("(() => { const b = document.querySelector('[title=\"Open menu\"]'); b && b.click(); return !!b })()"))
time.sleep(1)
print("download:", dt.eval(CLICK + "('Export progress')"))
time.sleep(3)
shot("10-save-dialog")
if KILL:
    kill_app()
tap_node(lambda n: n.get("text", "").upper() == "SAVE" and n.get("clickable") == "true", "save button")
time.sleep(12 if KILL else 3)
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
print("upload:", dt.eval(CLICK + "('Import progress')"))
time.sleep(2)
print("file input:", dt.eval("(() => { const i = document.querySelector('input[type=file]'); if (!i) return 'none'; i.click(); return 'clicked' })()"))
time.sleep(3)
shot("11-open-dialog")
if KILL:
    kill_app()
picked = tap_node(lambda n: n.get("text", "").startswith("leangame-" + GAME.replace("/", "-")), "saved file")
print("picked:", picked.get("text"))
time.sleep(12 if KILL else 3)
dt = DevTools(S)
if KILL:
    shot("11b-popup-after-restart")
    state = dt.eval("""(() => { const i = document.querySelector('input[type=file]');
      const b = [...document.querySelectorAll('button')].find(e => e.innerText.trim() === 'Import selected file');
      return {files: i ? [...i.files].map(f => f.name) : null, load: b ? !b.disabled : null} })()""")
    print("restarted app's import popup:", state)
    if not (state["files"] == [picked.get("text")] and state["load"]):
        sys.exit("the restarted app did not offer the picked file")
print("load:", dt.eval(CLICK + "('Import selected file')"))
time.sleep(2)
shot("12-after-import")
after = dt.eval("localStorage.getItem('game_progress')")
same = json.loads(after) == json.loads(before) if after else False
print("progress restored identical:", same)
if not same:
    print("after:", (after or "")[:400])
    sys.exit(1)
