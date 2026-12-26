#!/usr/bin/env python3
"""Exporting and importing the progress of several games, through the game UI and Android's
document dialogs (client/zz-progress-games.patch, zzzz-progress-whole-app.patch).

  progress_files_test.py [SCENARIO ...] [--website FILE]   (default: all scenarios)

The progress of three games is set up in local storage (some levels of every world completed;
a fourth game has only read its introduction, which is no progress), then:
  export         the popup lists exactly the three games, one is unchecked, the file holds the
                 other two as stored, and the popup says so: "Exported 2 games to the file …"
  export-cancel  the save dialog is cancelled: the popup says that no file was saved
  export-kill    Android ends the app while the save dialog is shown: the file is saved anyway
                 and the restarted app says what was exported
  import         the progress is wiped; the file's two games are listed with what the file and
                 the device have, and merging is on; both are imported, as exported, and the
                 popup says so
  merge          the device and the file each have a level the other lacks, and the reading
                 course: merged, both stay; with merging off, the file's replace them
  import-some    one of the two is unchecked: only the other one is imported
  import-kill    Android ends the app while the open dialog is shown: the restarted app lists
                 the file's games and imports them
  website        (--website FILE) a file of one game in the website's format, imported while
                 another game is open: it is the game whose worlds it has, the open game keeps
                 its progress
  invalid        a file that is not JSON, and one whose worlds no game has: errors, no import
  unknown        a file of the app with a game the app does not have: listed, not importable
  ambiguous      a website file whose world two games have: the player chooses the game, none
                 is guessed
  storage-full   local storage refuses the import: the popup says which games and why, and
                 nothing changes, stored or shown
  website-levels (--website FILE) the file with a level beyond the game's: no game is taken
  erase          "Export & Delete everything": cancelled, nothing is deleted; saved, the game's
                 progress is deleted and the popup says what was exported and that it was deleted
  erase-switch   (slowExport) another game is opened while the file is written: only the
                 exported game's progress is deleted
  erase-changed  (slowExport) the progress changes while the file is written: it is kept, and
                 the popup says why
  erase-refused  local storage refuses the record of what to delete (nothing is exported) or the
                 deletion (the file is saved): the popup says so, the progress stays
  slow           (test hook slowExport) export A is written slowly; meanwhile export B's dialog
                 is opened, and the app is ended there once A is written: both files hold their
                 games (A's write must not remove what the app keeps of B for this case)
The device's progress is put back at the end, and the files the test made in Downloads removed.
"""
import atexit, json, os, re, subprocess, sys, time
import xml.etree.ElementTree as ET
sys.path.insert(0, ".")
from device_test import DevTools, adb, PKG

S = "127.0.0.1:5555"
DL = "/sdcard/Download"
GAMES = ["leanprover-community/nng4", "djvelleman/stg4", "trequetrum/lean4game-logic"]
INTRO_ONLY = "k88-b/numbertheorygame"
OTHER = "hhu-adam/robo"  # the website file's game in `website`
WEBSITE_TITLE = "Scribble"  # its title in English
args = sys.argv[1:]
WEBSITE = None
if "--website" in args:
    i = args.index("--website")
    WEBSITE = args[i + 1]
    del args[i:i + 2]
SCENARIOS = args or ["export", "export-cancel", "export-kill", "import", "merge", "import-some",
                     "import-kill", "invalid", "unknown", "ambiguous", "storage-full", "erase",
                     "erase-switch", "erase-changed", "erase-refused", "slow"] + (["website", "website-levels"] if WEBSITE else [])
failures = []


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


def check(ok, what):
    print(("ok   " if ok else "FAIL ") + what)
    if not ok:
        failures.append(what)
        shot("fail-" + re.sub(r"\W+", "-", what)[:40])
    return ok


def shot(name):
    with open(f"shots/{name}.png", "wb") as f:
        f.write(subprocess.run(["adb", "-s", S, "exec-out", "screencap", "-p"],
                               stdin=subprocess.DEVNULL, capture_output=True).stdout)


def kill_app():
    """Ends the app in the background, as Android does when it needs the memory."""
    pid = adb(S, "shell", "pidof", PKG, check=False).strip()
    adb(S, "shell", "am", "kill", PKG)
    time.sleep(2)
    after = adb(S, "shell", "pidof", PKG, check=False).strip()
    print(f"  killed the app while the dialog was shown: pid {pid} -> {after or 'none'}")
    if not pid or after:
        sys.exit("the app was not ended")


def ui_nodes():
    adb(S, "shell", "uiautomator", "dump", "/sdcard/ui.xml")
    return list(ET.fromstring(adb(S, "shell", "cat", "/sdcard/ui.xml")).iter("node"))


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


def save():
    tap_node(lambda n: n.get("text", "").upper() == "SAVE" and n.get("clickable") == "true", "save button")


def pick(name):
    return tap_node(lambda n: n.get("text", "") == name, f"file {name}")


def page(path=None):
    """The app's page (started if needed), at `path` if given"""
    if PKG not in adb(S, "shell", "pidof", PKG, check=False) or path is None:
        adb(S, "shell", "am", "start", "-n", f"{PKG}/.MainActivity")
        time.sleep(5)
    dt = DevTools(S)
    if path is not None:
        dt.eval(f"location.href = {json.dumps(path)}; true")
        time.sleep(5)
        dt = DevTools(S)
    return dt


CLICK = """(label => { const b = [...document.querySelectorAll('button, a, [role=menuitem]')]
  .find(e => (e.innerText && e.innerText.trim() === label) || e.title === label); if (!b) return 'missing ' + label; b.click(); return 'ok' })"""


def menu(dt, entry):
    dt.eval("(() => { const b = document.querySelector('[title=\"Open menu\"]'); b && b.click(); return !!b })()")
    time.sleep(1)
    r = dt.eval(CLICK + f"({json.dumps(entry)})")
    time.sleep(2)
    return r


POPUP = """(() => { const d = [...document.querySelectorAll('dialog')].find(d => d.open); if (!d) return null;
  const inputs = type => [...d.querySelectorAll(`input[type=${type}]`)].map(b =>
    ({label: b.labels[0].innerText, checked: b.checked, disabled: b.disabled}))
  const merge = d.querySelector('input[type=checkbox][aria-describedby]')
  return {text: d.innerText, boxes: inputs('checkbox').slice(0, merge ? -1 : undefined), radios: inputs('radio'),
    merge: merge && merge.checked} })()"""


def popup(dt):
    return dt.eval(POPUP)


def result_popup(dt, timeout=20):
    """The popup once it shows how saving ended (the app writes the file first)"""
    end = time.time() + timeout
    while True:
        p = popup(dt)
        if time.time() > end or not (p and "Choose where to save" in p["text"]):
            return p
        time.sleep(1)


def set_box(dt, title, on):
    return dt.eval(f"""(() => {{ const d = [...document.querySelectorAll('dialog')].find(d => d.open);
      const b = [...d.querySelectorAll('input[type=checkbox]')].find(b => b.labels[0].innerText.startsWith({json.dumps(title)}));
      if (!b) return 'missing'; if (b.checked !== {json.dumps(on)}) b.click(); return b.checked }})()""")


def press(dt, label):
    r = dt.eval(f"""(() => {{ const d = [...document.querySelectorAll('dialog')].find(d => d.open);
      const b = d && [...d.querySelectorAll('button')].find(e => e.innerText.trim() === {json.dumps(label)});
      if (!b) return 'missing'; if (b.disabled) return 'disabled'; b.click(); return 'ok' }})()""")
    time.sleep(2)
    return r


CLOSE = """(() => { const d = [...document.querySelectorAll('dialog')].find(d => d.open);
  const b = d && d.querySelector('button[title]'); b && b.click(); return !!b })()"""


def close(dt):
    dt.eval(CLOSE)
    time.sleep(1)


def stored(dt):
    return json.loads(dt.eval("localStorage.getItem('game_progress')") or '{"games": {}}')["games"]


def set_stored(dt, games):
    dt.eval(f"localStorage.setItem('game_progress', JSON.stringify({{games: {json.dumps(games)}}})); location.reload(); true")
    time.sleep(5)
    return DevTools(S)


def game_data(dt, game):
    return dt.eval(f"fetch('/api/data/{game}/game').then(r => r.json())")


def setup(dt):
    """three games with progress, one with only its introduction read; their summaries"""
    games, expect = {}, {}
    for k, g in enumerate(GAMES):
        data = game_data(dt, g)
        sizes = data["worldSize"]
        prog = {"inventory": [], "difficulty": 2, "readIntro": True, "data": {}}
        done = levels = worlds = 0
        for i, (w, n) in enumerate(sorted(sizes.items())):
            m = n if i % 2 == 0 else min(n, k + 1) - 1  # whole worlds and partial ones
            prog["data"][w] = {"readIntro": True}
            for lv in range(1, m + 1):
                prog["data"][w][str(lv)] = {"proof": ["sorry"], "selections": [], "completed": True, "help": []}
            done += max(m, 0)
            worlds += m == n
            levels += n
        games[f"g/{g}"] = prog
        expect[f"g/{g}"] = (data["title"], f"{worlds}/{len(sizes)} worlds, {done}/{levels} levels")
    games[f"g/{INTRO_ONLY}"] = {"inventory": [], "difficulty": 2, "readIntro": True, "data": {}}
    return games, expect


def put_file(name, text):
    """A file in Downloads that the file picker lists (pushed: one written by the shell after an
    earlier one of its name was deleted is not listed)"""
    import tempfile
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
        f.write(text)
    adb(S, "push", f.name, f"{DL}/{name}")
    adb(S, "shell", "touch", f"{DL}/{name}")
    os.unlink(f.name)


def downloads():
    return set(adb(S, "shell", "ls", DL).splitlines())


def exported_name(text):
    m = re.search(r"“([^”]+)”", text or "")
    return m and m.group(1)


dt = page(f"/g/{GAMES[0]}")
# the device's progress, put back at the end: the tests after this one expect it
ORIGINAL = dt.eval("localStorage.getItem('game_progress')")
NOTEBOOK = dt.eval("localStorage.getItem('lean-reader-v1')")  # the reading course's


@atexit.register
def restore():
    """Puts the device's progress back, also when a scenario stops the test, and removes the
    files the test made in Downloads (the exports stay, for a look)"""
    set_hooks(None)
    made = ["broken.json", "strange.json", "two.json", "ambiguous.json", "levels.json", "full.json", "merge.json"]
    if WEBSITE:
        made.append(WEBSITE.rsplit("/", 1)[-1])
    adb(S, "shell", "rm -f " + " ".join(f"'{DL}/{n}'" for n in made))
    dt = page()
    for key, value in (("game_progress", ORIGINAL), ("lean-reader-v1", NOTEBOOK)):
        dt.eval(f"localStorage.removeItem('{key}'); true" if value is None else
                f"localStorage.setItem('{key}', {json.dumps(value)}); true")
    dt.eval("location.reload(); true")
    time.sleep(5)
    print("restored the device's progress")


dt.eval("localStorage.removeItem('lean-reader-v1'); true")
GAMESTORE, EXPECT = setup(dt)
dt = set_stored(dt, GAMESTORE)
check(stored(dt) == GAMESTORE, "set up the progress of four games")
exported = None  # (file name, games in it)

if "export" in SCENARIOS or "import" in SCENARIOS or "import-some" in SCENARIOS or "import-kill" in SCENARIOS:
    print("== export")
    print("  menu:", menu(dt, "Export progress"))
    p = popup(dt)
    labels = [b["label"] for b in p["boxes"]] if p else []
    print("  listed:", labels)
    check(len(labels) == 3 and all(any(l.startswith(EXPECT[f"g/{g}"][0]) for l in labels) for g in GAMES),
          "the export lists the three games with progress, not the one with only its introduction")
    check(all(any(EXPECT[f"g/{g}"][0] in l and EXPECT[f"g/{g}"][1] in l for l in labels) for g in GAMES),
          "each with its worlds and levels: " + "; ".join(v[1] for v in EXPECT.values()))
    print("  uncheck:", set_box(dt, EXPECT[f"g/{GAMES[2]}"][0], False))
    before = downloads()
    print("  export:", press(dt, "Export"))
    shot("20-save-dialog")
    save()
    time.sleep(2)
    dt = DevTools(S)
    p = result_popup(dt)
    print("  popup:", p and p["text"])
    name = exported_name(p and p["text"])
    check(bool(p) and "Exported 2 games to the file" in p["text"] and name in downloads() - before,
          "the popup says that 2 games were exported, to the new file")
    check(bool(p) and all(EXPECT[f"g/{g}"][0] in p["text"] and EXPECT[f"g/{g}"][1] in p["text"] for g in GAMES[:2])
          and EXPECT[f"g/{GAMES[2]}"][0] not in p["text"], "it lists the two games with their worlds and levels")
    shot("21-exported")
    f = json.loads(adb(S, "shell", f"cat '{DL}/{name}'")) if name else {}
    check(f.get("format") == "lean-offline-progress" and f["games"] == {k: GAMESTORE[k] for k in [f"g/{g}" for g in GAMES[:2]]},
          "the file holds the two checked games, as stored")
    exported = (name, [f"g/{g}" for g in GAMES[:2]])
    close(dt)

if "export-cancel" in SCENARIOS:
    print("== export-cancel")
    dt = page()
    menu(dt, "Export progress")
    before = downloads()
    print("  export:", press(dt, "Export"))
    time.sleep(1)
    adb(S, "shell", "input", "keyevent", "KEYCODE_BACK")
    time.sleep(3)
    dt = DevTools(S)
    p = popup(dt)
    print("  popup:", p and p["text"])
    check(bool(p) and "Export cancelled: no file was saved." in p["text"], "the popup says that the export was cancelled")
    check(downloads() == before, "no file was saved")
    close(dt)

if "export-kill" in SCENARIOS:
    print("== export-kill")
    dt = page()
    menu(dt, "Export progress")
    before = downloads()
    print("  export:", press(dt, "Export"))
    kill_app()
    save()
    time.sleep(14)
    dt = DevTools(S)
    p = result_popup(dt)
    print("  popup:", p and p["text"])
    name = exported_name(p and p["text"])
    check(bool(p) and "Exported 3 games to the file" in p["text"] and name in downloads() - before,
          "the restarted app says that 3 games were exported, to the new file")
    f = json.loads(adb(S, "shell", f"cat '{DL}/{name}'")) if name else {}
    check(f.get("games") == {f"g/{g}": GAMESTORE[f"g/{g}"] for g in GAMES}, "the file holds the three games")
    shot("22-exported-after-restart")


def import_file(dt, name, kill=False):
    menu(dt, "Import progress")
    print("  file input:", dt.eval("(() => { const i = document.querySelector('dialog[open] input[type=file]'); if (!i) return 'none'; i.click(); return 'clicked' })()"))
    time.sleep(3)
    if kill:
        kill_app()
    pick(name)
    time.sleep(14 if kill else 4)
    return DevTools(S)


if exported and "import" in SCENARIOS:
    print("== import")
    dt = set_stored(page(), {})
    dt = import_file(dt, exported[0])
    p = popup(dt)
    print("  popup:", p)
    check(bool(p) and len(p["boxes"]) == 2 and all(b["checked"] and not b["disabled"] for b in p["boxes"]),
          "the file's two games are listed and checked")
    check(bool(p) and p["merge"] is True, "merging is on by default")
    check(bool(p) and all(EXPECT[g][1] in p["text"] for g in exported[1]) and p["text"].count("No progress on this device yet.") == 2,
          "with what the file has and that the device has nothing")
    shot("23-import-list")
    print("  import:", press(dt, "Import"))
    p = popup(dt)
    print("  popup:", p and p["text"])
    check(bool(p) and "Imported 2 games:" in p["text"] and all(EXPECT[g][1] in p["text"] for g in exported[1]),
          "the popup says that 2 games were imported, with their worlds and levels")
    check(stored(dt) == {g: GAMESTORE[g] for g in exported[1]}, "the progress is as exported")
    shot("24-imported")
    close(dt)

if "merge" in SCENARIOS:
    print("== merge")
    g, lesson = f"g/{GAMES[0]}", page().eval("fetch('/reading/course.json').then(r => r.json()).then(c => c.chapters[0].lessons[0].id)")
    world = sorted(GAMESTORE[g]["data"])[0]

    def progress(level, note):
        done = {"proof": [note], "selections": [], "completed": True, "help": []}
        return ({"inventory": [], "difficulty": 2, "readIntro": True, "data": {world: {"readIntro": True, level: done}}},
                {"format": "lean-reader", "version": 1, "courseRevision": 2, "language": "en", "size": "normal",
                 "seen": [], "last": None, "lessons": {}, "notes": {lesson: note}})

    mine, theirs = progress("1", "device"), progress("2", "file")
    put_file("merge.json", json.dumps({"format": "lean-offline-progress", "version": 1, "games": {g: theirs[0], "lean-reader": theirs[1]}}))
    for merge in (True, False):
        dt = page()
        dt.eval(f"localStorage.setItem('lean-reader-v1', {json.dumps(json.dumps(mine[1]))}); true")
        dt = import_file(set_stored(dt, {g: mine[0]}), "merge.json")
        if not merge:
            dt.eval("document.querySelector('dialog[open] input[aria-describedby]').click(); true")
        p = popup(dt)
        check(bool(p) and p["merge"] is merge and any(b["label"].startswith("Tutorial") for b in p["boxes"]),
              f"the game and the reading course are listed, merging {'on' if merge else 'off'}")
        print("  import:", press(dt, "Import"))
        levels = {k for k in stored(dt)[g]["data"][world] if k != "readIntro"}
        note = json.loads(dt.eval("localStorage.getItem('lean-reader-v1')"))["notes"][lesson]
        check((levels, note) == (({"1", "2"}, "device\n\nfile") if merge else ({"2"}, "file")),
              "both levels and notes stay" if merge else "the file's progress replaces the device's")
        close(dt)
    dt.eval("localStorage.removeItem('lean-reader-v1'); true")

if exported and "import-some" in SCENARIOS:
    print("== import-some")
    dt = set_stored(page(), {f"g/{GAMES[1]}": GAMESTORE[f"g/{GAMES[1]}"] | {"data": {}}})
    dt = import_file(dt, exported[0])
    print("  uncheck:", set_box(dt, EXPECT[f"g/{GAMES[1]}"][0], False))
    print("  import:", press(dt, "Import"))
    p = popup(dt)
    print("  popup:", p and p["text"])
    check(bool(p) and "Imported 1 game:" in p["text"] and EXPECT[f"g/{GAMES[1]}"][0] not in p["text"],
          "only the checked game is imported, and the popup says so")
    s = stored(dt)
    check(s.get(f"g/{GAMES[0]}") == GAMESTORE[f"g/{GAMES[0]}"] and s.get(f"g/{GAMES[1]}", {}).get("data") == {},
          "the unchecked game keeps its progress on the device")
    close(dt)

if exported and "import-kill" in SCENARIOS:
    print("== import-kill")
    dt = set_stored(page(), {})
    dt = import_file(dt, exported[0], kill=True)
    p = popup(dt)
    print("  popup:", p)
    check(bool(p) and len(p["boxes"]) == 2 and all(b["checked"] for b in p["boxes"]),
          "the restarted app's popup lists the file's two games")
    print("  import:", press(dt, "Import"))
    check(stored(DevTools(S)) == {g: GAMESTORE[g] for g in exported[1]}, "they are imported")
    close(dt)

if WEBSITE and "website" in SCENARIOS:
    print("== website")
    name = WEBSITE.rsplit("/", 1)[-1]
    web = json.load(open(WEBSITE))
    put_file(name, open(WEBSITE).read())
    dt = set_stored(page(f"/g/{GAMES[0]}"), {f"g/{GAMES[0]}": GAMESTORE[f"g/{GAMES[0]}"]})
    dt = import_file(dt, name)
    p = popup(dt)
    print("  popup:", p)
    label = p["boxes"][0]["label"] if p and len(p["boxes"]) == 1 else ""
    check(label.startswith(WEBSITE_TITLE) and not label.startswith(EXPECT[f"g/{GAMES[0]}"][0]),
          f"the file is taken as {WEBSITE_TITLE}'s ({OTHER}), though {GAMES[0]} is open")
    print("  import:", press(dt, "Import"))
    p = popup(dt)
    print("  popup:", p and p["text"])
    s = stored(DevTools(S))
    got = s.get(f"g/{OTHER}", {})
    check(got.get("data", {}).keys() == web["data"].keys() and s.get(f"g/{GAMES[0]}") == GAMESTORE[f"g/{GAMES[0]}"],
          "its progress is the game's, and the open game keeps its own")
    shot("25-website-imported")
    close(dt)

if "invalid" in SCENARIOS:
    print("== invalid")
    put_file("broken.json", "not json\n")
    put_file("strange.json", json.dumps({"inventory": [], "difficulty": 2, "readIntro": True,
                                         "data": {"NoSuchWorld": {"readIntro": True}}}))
    dt = page()
    before = stored(dt)
    for name, text in [("broken.json", "This is not a valid progress file"), ("strange.json", "no game of this app has its worlds")]:
        dt = import_file(dt, name)
        p = popup(dt)
        print("  popup:", p and p["text"])
        check(bool(p) and text in p["text"] and press(dt, "Import") == "disabled", f"{name}: the error, nothing to import")
        close(dt)
    check(stored(dt) == before, "the progress is unchanged")

if "unknown" in SCENARIOS:
    print("== unknown")
    f = {"format": "lean-offline-progress", "version": 1, "games": {
        "g/someone/elsewhere": GAMESTORE[f"g/{GAMES[0]}"], f"g/{GAMES[1]}": GAMESTORE[f"g/{GAMES[1]}"]}}
    put_file("two.json", json.dumps(f))
    dt = set_stored(page(), {})
    dt = import_file(dt, "two.json")
    p = popup(dt)
    print("  popup:", p)
    boxes = {b["label"].split("\n")[0]: b for b in p["boxes"]} if p else {}
    check(any(b["disabled"] and not b["checked"] and "not in this app" in b["label"] for b in boxes.values())
          and sum(not b["disabled"] for b in boxes.values()) == 1, "the unknown game is listed but cannot be imported")
    press(dt, "Import")
    check(stored(DevTools(S)) == {f"g/{GAMES[1]}": GAMESTORE[f"g/{GAMES[1]}"]}, "the known one is imported")
    close(dt)

if "erase" in SCENARIOS:
    print("== erase")
    g = f"g/{GAMES[0]}"
    dt = set_stored(page(f"/{g}"), {g: GAMESTORE[g]})
    for cancel in (True, False):
        dt.eval("(() => { const b = document.querySelector('[title=\"Open menu\"]'); b && b.click(); return !!b })()")
        time.sleep(1)
        print("  erase:", dt.eval("(() => { const b = [...document.querySelectorAll('button, a')].find(e => e.title === 'Clear progress'); if (!b) return 'missing'; b.click(); return b.title })()"))
        time.sleep(2)
        before = downloads()
        print("  export & delete:", press(dt, "Export & Delete everything"))
        time.sleep(1)
        if cancel:
            adb(S, "shell", "input", "keyevent", "KEYCODE_BACK")
        else:
            save()
        time.sleep(4)
        dt = DevTools(S)
        p = result_popup(dt)
        print("  popup:", p and p["text"])
        s = stored(dt)
        if cancel:
            check(s.get(g) == GAMESTORE[g] and bool(p) and "Export cancelled" in p["text"],
                  "cancelled: the progress is kept, and the popup says that nothing was saved")
        else:
            name = exported_name(p and p["text"])
            check((s.get(g) is None or not s[g]["data"]) and bool(p) and "Exported 1 game to the file" in p["text"]
                  and name in downloads() - before, "saved: the progress is deleted, and the popup says what was exported")
            f = json.loads(adb(S, "shell", f"cat '{DL}/{name}'")) if name else {}
            check(f.get("games") == {g: GAMESTORE[g]}, "the file holds the game's progress")
            check(bool(p) and f"The progress of {EXPECT[g][0]} was deleted from this device." in p["text"],
                  "the popup says that the game's progress was deleted")
        close(dt)
        time.sleep(1)

def export_and_delete(dt):
    """Export & Delete in the current game, up to the save dialog"""
    dt.eval("(() => { const b = document.querySelector('[title=\"Open menu\"]'); b && b.click(); return !!b })()")
    time.sleep(1)
    print("  erase:", dt.eval("(() => { const b = [...document.querySelectorAll('button, a')].find(e => e.title === 'Clear progress'); if (!b) return 'missing'; b.click(); return b.title })()"))
    time.sleep(2)
    print("  export & delete:", press(dt, "Export & Delete everything"))
    time.sleep(1)


if "erase-switch" in SCENARIOS or "erase-changed" in SCENARIOS:
    # a slow save: the player goes on while the file is written
    adb(S, "shell", "am", "force-stop", PKG)
    set_hooks({"slowExport": "6000"})
    a, b = f"g/{GAMES[0]}", f"g/{GAMES[1]}"
    for scenario in ("erase-switch", "erase-changed"):
        if scenario not in SCENARIOS:
            continue
        print("== " + scenario)
        dt = set_stored(page(f"/{a}"), {a: GAMESTORE[a], b: GAMESTORE[b]})
        export_and_delete(dt)
        save()
        time.sleep(1)
        if scenario == "erase-switch":
            # to the other game while A's file is written: A's progress goes, B's stays
            dt = page(f"/{b}")
            time.sleep(10)
            dt = DevTools(S)
            s, p = stored(dt), popup(dt)
            print("  popup:", p and p["text"])
            check(a not in s and s.get(b) == GAMESTORE[b], "only the exported game's progress is deleted, not the open one's")
            check(bool(p) and f"The progress of {EXPECT[a][0]} was deleted from this device." in p["text"],
                  "the popup names the game whose progress was deleted")
        else:
            # A's progress changes while its file is written: it is kept
            changed = json.loads(json.dumps(GAMESTORE[a]))
            changed["difficulty"] = 1
            dt = set_stored(DevTools(S), {a: changed, b: GAMESTORE[b]})
            time.sleep(8)
            dt = DevTools(S)
            s, p = stored(dt), popup(dt)
            print("  popup:", p and p["text"])
            check(s.get(a) == changed and s.get(b) == GAMESTORE[b], "the changed progress is kept")
            check(bool(p) and f"The progress of {EXPECT[a][0]} was not deleted: it changed after the export." in p["text"],
                  "the popup says why it was not deleted")
        close(dt)
    adb(S, "shell", "am", "force-stop", PKG)
    set_hooks(None)

REFUSE = """(key => { const set = Storage.prototype.setItem; Storage.prototype.setItem = function (k, v) {
  if (k === key) throw new Error('QuotaExceededError (test)'); return set.call(this, k, v) }; return true })"""

if "erase-refused" in SCENARIOS:
    # local storage refuses the record of what to delete, or the deletion itself
    a, b = f"g/{GAMES[0]}", f"g/{GAMES[1]}"
    for key in ("lean-offline-erase-after-export", "game_progress"):
        print("== erase-refused: " + key)
        dt = set_stored(page(f"/{a}"), {a: GAMESTORE[a], b: GAMESTORE[b]})
        dt.eval(REFUSE + f"({json.dumps(key)})")
        before = downloads()
        export_and_delete(dt)
        if key == "game_progress":
            save()
        time.sleep(3)
        dt = DevTools(S)
        p = result_popup(dt)
        print("  popup:", p and p["text"])
        s = stored(dt)
        check(s.get(a) == GAMESTORE[a] and s.get(b) == GAMESTORE[b], "the progress is kept")
        if key == "game_progress":
            check(bool(p) and "Exported 1 game to the file" in p["text"]
                  and f"The progress of {EXPECT[a][0]} was not deleted: Error: QuotaExceededError (test)" in p["text"],
                  "saved, and the popup says that the progress was not deleted, and why")
        else:
            check(bool(p) and "Export failed" in p["text"] and f"The progress of {EXPECT[a][0]} was not deleted." in p["text"]
                  and not (downloads() - before), "nothing saved, and the popup says so and that the progress is kept")
        close(dt)
        menu(dt, "Export progress")
        p = popup(dt)
        labels = [x["label"] for x in p["boxes"]] if p else []
        check(any(l.startswith(EXPECT[a][0]) for l in labels), "the page still shows the game's progress")
        close(dt)
        dt.eval("location.reload(); true")  # storage works again
        time.sleep(5)

if "ambiguous" in SCENARIOS:
    print("== ambiguous")
    dt = page()
    sizes = {}
    for gm in dt.eval("fetch('/api/games').then(r => r.json())"):
        gid = f"{gm['owner']}/{gm['repo']}".lower()
        sizes[gid] = game_data(dt, gid).get("worldSize", {})
    pair = next(((x, y, w) for x in sizes for y in sizes if x < y for w in sizes[x]
                 if w in sizes[y] and sizes[x][w] >= 1 and sizes[y][w] >= 1), None)
    if not pair:
        print("  no two games share a world: nothing to test")
    else:
        x, y, w = pair
        print("  shared world:", w, "of", x, "and", y)
        level = {"proof": ["rfl"], "selections": [], "completed": True, "help": []}
        one = {"inventory": [], "difficulty": 2, "readIntro": True, "data": {w: {"readIntro": True, "1": level}}}
        put_file("ambiguous.json", json.dumps(one))
        dt = set_stored(dt, {})
        dt = import_file(dt, "ambiguous.json")
        p = popup(dt)
        print("  popup:", p)
        check(bool(p) and "it fits several games" in p["text"] and len(p["radios"]) >= 2
              and not any(r["checked"] for r in p["radios"]) and press(dt, "Import") == "disabled",
              "a file that fits several games: the player chooses, none is guessed")
        title = game_data(dt, y)["title"]
        dt.eval(f"""(() => {{ const r = [...document.querySelectorAll('dialog[open] input[type=radio]')]
          .find(r => r.labels[0].innerText.startsWith({json.dumps(title)})); r && r.click(); return !!r }})()""")
        print("  import:", press(dt, "Import"))
        s = stored(DevTools(S))
        check(list(s) == [f"g/{y}"] and s[f"g/{y}"]["data"] == one["data"], "the chosen game gets the progress")
        close(dt)

if exported and "storage-full" in SCENARIOS:
    print("== storage-full")
    a = f"g/{GAMES[0]}"
    dt = set_stored(page(), {a: GAMESTORE[a]})
    dt.eval("""(() => { const set = Storage.prototype.setItem; Storage.prototype.setItem = function (k, v) {
      if (k === 'game_progress') throw new Error('QuotaExceededError (test)'); return set.call(this, k, v) }; return true })()""")
    put_file("full.json", adb(S, "shell", f"cat '{DL}/{exported[0]}'"))  # newest, so listed first
    dt = import_file(dt, "full.json")
    print("  import:", press(dt, "Import"))
    p = popup(dt)
    print("  popup:", p and p["text"])
    check(bool(p) and "These games could not be imported:" in p["text"] and "QuotaExceededError (test)" in p["text"],
          "storage refuses: the popup says which games were not imported, and why")
    close(dt)
    menu(dt, "Export progress")
    p = popup(dt)
    labels = [x["label"] for x in p["boxes"]] if p else []
    print("  export lists:", labels)
    check(stored(dt) == {a: GAMESTORE[a]} and len(labels) == 1 and labels[0].startswith(EXPECT[a][0]),
          "nothing changed, neither stored nor shown")
    close(dt)
    # a new page: storage works again
    dt.eval("location.reload(); true")
    time.sleep(5)

if WEBSITE and "website-levels" in SCENARIOS:
    print("== website-levels")
    web = json.load(open(WEBSITE))
    world = next(iter(web["data"]))
    web["data"][world]["999"] = {"proof": [], "selections": [], "completed": True, "help": []}
    put_file("levels.json", json.dumps(web))
    dt = import_file(page(), "levels.json")
    p = popup(dt)
    print("  popup:", p and p["text"])
    check(bool(p) and "no game of this app has its worlds and levels" in p["text"] and press(dt, "Import") == "disabled",
          "a level beyond the game's: no game is guessed")
    close(dt)

if "slow" in SCENARIOS:
    print("== slow")
    adb(S, "shell", "am", "force-stop", PKG)
    set_hooks({"slowExport": "6000"})
    dt = set_stored(page(f"/g/{GAMES[0]}"), {f"g/{g}": GAMESTORE[f"g/{g}"] for g in GAMES[:2]})
    before = downloads()
    menu(dt, "Export progress")
    print("  uncheck B's game in A:", set_box(dt, EXPECT[f"g/{GAMES[1]}"][0], False))
    print("  export A:", press(dt, "Export"))
    save()
    t0 = time.time()
    time.sleep(2)
    dt = DevTools(S)
    close(dt)
    menu(dt, "Export progress")
    print("  uncheck A's game in B:", set_box(dt, EXPECT[f"g/{GAMES[0]}"][0], False))
    print("  export B:", press(dt, "Export"))
    time.sleep(max(0, t0 + 9 - time.time()))  # A written, B's dialog still shown
    kill_app()
    save()
    time.sleep(14)
    set_hooks(None)
    new = sorted(downloads() - before)
    files = {n: json.loads(adb(S, "shell", f"cat '{DL}/{n}'") or "{}") for n in new}
    print("  files:", {n: sorted(f.get("games", {})) for n, f in files.items()})
    want = [{f"g/{GAMES[0]}": GAMESTORE[f"g/{GAMES[0]}"]}, {f"g/{GAMES[1]}": GAMESTORE[f"g/{GAMES[1]}"]}]
    check(len(files) == 2 and all(any(f.get("games") == w for f in files.values()) for w in want),
          "both exports are saved, each with its game")
    p = popup(DevTools(S))
    print("  popup:", p and p["text"])
    check(bool(p) and "Exported 1 game to the file" in p["text"], "the restarted app reports B's export")

print("FAILURES:" if failures else "ALL OK", *failures, sep="\n  ")
sys.exit(1 if failures else 0)
