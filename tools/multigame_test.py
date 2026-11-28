#!/usr/bin/env python3
"""Multi-game and lazy-install tests on a redroid container. Run on the container's host
(needs `sudo docker exec redroid`), next to device_test.py, with the app already installed.

  multigame_test.py fresh        clear app data, launch: eager install only; NNG check
  multigame_test.py robo         clear data; open Robo: lazy install (phases), checks, UI solve,
                                 languages, images
  multigame_test.py switch       clear data; Robo -> NNG -> Robo while Robo installs
  multigame_test.py concurrent   clear data; prefetch and start Robo at the same time
  multigame_test.py interrupt    clear data; kill the app while Robo's files are moved into
                                 place; relaunch: recovery, then Robo works
  multigame_test.py storage      clear data; too little storage for Robo: dialog, NNG still
                                 works; free space, Retry: Robo works
  multigame_test.py record-kill  killed after a bundle's record is written, before its journal is
                                 deleted: the finished bundle is kept, not rolled back
  multigame_test.py rollback-kill  killed during promotion, then again while recovery rolls
                                 that bundle back: the next start finishes recovery
  multigame_test.py recreate     the activity is destroyed and recreated (process alive) during
                                 the first-launch install and during Robo's install
  (these three need a test build: pauses come from files/test-hooks.json)
  multigame_test.py upgrade-interrupted OLD.apk NEW.apk
                                 fresh OLD, killed while Robo's files are moved into place, then
                                 upgraded to NEW whose bundles differ: recovery, every record a
                                 bundle of NEW, consistent files, Robo works
  multigame_test.py all-games    clear data; every installed game in turn: lazy install, the
                                 reference solution of a first level completes, a wrong proof
                                 fails, a library theorem the level does not allow is refused, its
                                 page renders in every language; files match records
  multigame_test.py world-map    clear data; every installed game's world map: worlds, paths,
                                 top-down layout, spacing; level 1 opened by clicking the map
  multigame_test.py goal-tabs    clear data; Robo Babylon 5 with several goals: the input is
                                 disabled while another goal than the first is shown (older
                                 steps, insertion, Raw mask, other level); NNG: the message
                                 "Intermediate goal solved"
  multigame_test.py errors       clear data; commands whose errors Lean lost (ambiguous tactic
                                 syntax) report them
  multigame_test.py lost-retry   clear data; a lost error simulated (test hook): the app reports
                                 that Lean stopped; correcting the command in the game works
  multigame_test.py inventory-names  clear data; Robo's two "subset_iff" by their full names
  multigame_test.py copy         clear data; tapping monospaced text copies it
  multigame_test.py sideways     a sideways drag does not pull the proof off the screen
  multigame_test.py solve GAME   (data kept) solve GAME's first level through the UI: progress
                                 for save_roundtrip_test.py
  multigame_test.py upgrade-full OLD.apk NEW.apk
                                 OLD with NNG progress (ui_test.py) and NNG's and Robo's libraries
                                 installed, upgraded to NEW: progress kept, every record a bundle
                                 of NEW, consistent files, NNG and Robo work (Robo refuses a
                                 library theorem it does not allow), then all games work
Each prints its observations and exits 1 on a failed expectation.
"""
import json, re, subprocess, sys, time, zipfile
from pathlib import Path
import xml.etree.ElementTree as ET
sys.path.insert(0, ".")
from device_test import DevTools, adb, PKG

S = "127.0.0.1:5555"
LIB = f"/data/data/{PKG}/files/lib"
NNG, ROBO = "leanprover-community/nng4", "hhu-adam/robo"
failed = []


def expect(ok, what):
    print(("ok   " if ok else "FAIL ") + what)
    if not ok:
        failed.append(what)


def sh(cmd):
    return subprocess.run(["sudo", "docker", "exec", "redroid", "sh", "-c", cmd],
                          capture_output=True, text=True).stdout


def shot(name):
    with open(f"shots/{name}.png", "wb") as f:
        f.write(subprocess.run(["adb", "-s", S, "exec-out", "screencap", "-p"],
                               stdin=subprocess.DEVNULL, capture_output=True).stdout)


def lib_state(label):
    print(f"-- {label}:")
    print(sh(f"du -sm {LIB}/lean/*/* {LIB}/games/*/* 2>/dev/null; ls {LIB}/.bundles 2>/dev/null | wc -l"))


def lean_procs():
    return [p for p in adb(S, "shell", "pidof liblean.so", check=False).split() if p]


HOOKS = f"/data/data/{PKG}/files/test-hooks.json"


def set_hooks(hooks):
    """Pauses for the next app start (test builds), e.g. {"afterRecord": 8000}; None removes."""
    if hooks is None:
        sh(f"rm -f {HOOKS}")
    else:
        # as the app's user: a root-owned files/ would make the app's own writes fail
        sh(f"d=/data/data/{PKG}; u=$(stat -c %u $d); mkdir -p $d/files && echo '{json.dumps(hooks)}' > {HOOKS} "
           f"&& chown $u:$u $d/files {HOOKS} && chmod 644 {HOOKS}; restorecon -R $d/files 2>/dev/null")


def launch(clear=False, hooks=None):
    if clear:
        adb(S, "shell", "am", "force-stop", PKG)
        adb(S, "shell", "pm", "clear", PKG)
    set_hooks(hooks)
    adb(S, "logcat", "-c")
    t0 = time.time()
    adb(S, "shell", "am", "start", "-n", f"{PKG}/.MainActivity")
    while "webview_devtools_remote" not in adb(S, "shell", "cat", "/proc/net/unix"):
        if "FATAL" in adb(S, "logcat", "-d", "-s", "AndroidRuntime:E"):
            sys.exit("app crashed:\n" + adb(S, "logcat", "-d", "-s", "AndroidRuntime:E"))
        if time.time() - t0 > 600:
            sys.exit("timeout waiting for the WebView")
        time.sleep(0.5)
    print(f"WebView up after {time.time() - t0:.1f}s")
    time.sleep(3)
    return DevTools(S)


JS = r"""
window.__t = {
  async start(game) { const r = await fetch(`/api/lean/start/${game}`, {method: 'POST'}); return [r.status, await r.json()] },
  async inst(id) { return await (await fetch(`/api/lean/instances/${id}`)).json() },
  async inv(game) { const j = await (await fetch(`/api/data/${game}/inventory`)).json(); return [...j.tactics, ...j.theorems, ...j.definitions].map(t => t.name) },
  // inventory as the client sends it: the items locked in this level that the player unlocked
  // elsewhere; none for a player who completed the levels before this one
  async check(id, game, world, level, tactics, inventory = []) {
    const t = Date.now()
    const r = await fetch(`/api/lean/instances/${id}/check`, {method: 'POST', headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({world, level, difficulty: 2, inventory, tactics})})
    const text = await r.text(); let j = null; try { j = JSON.parse(text) } catch (e) {}
    return {status: r.status, ms: Date.now() - t, completed: j && j.completed, error: r.status !== 200 ? text.slice(0, 300) : undefined,
      diagnostics: j && j.steps ? j.steps.flatMap(s => s.diagnostics.map(d => d.message.slice(0, 100))) : undefined,
      steps: j && j.steps ? j.steps.map(s => s.diagnostics.map(d => [d.severity, d.message.slice(0, 200)])) : undefined}
  },
}; true
"""


def api(dt):
    dt.eval(JS)
    return dt


def start(dt, game):
    status, j = dt.eval(f"__t.start('{game}')")
    return status, j["id"]


def poll_phases(dt, iid, until_ready=True, timeout=600):
    """Phases of the instance until it is running and idle (or exited)."""
    seen, t0 = [], time.time()
    while time.time() - t0 < timeout:
        j = dt.eval(f"__t.inst('{iid}')")
        ph = (j["status"], j["phase"])
        if not seen or seen[-1][0] != ph:
            seen.append((ph, round(time.time() - t0, 1)))
        if j["status"] == "exited" or (j["status"] == "running" and j["phase"] == "idle"):
            return seen, j
        time.sleep(0.3)
    return seen, None


ROBO_L1 = ("Logo", 1)


def reference(gid, world, level):
    """The reference solution, as diff_check.py extracts it, from the installed level file."""
    meta = json.loads(sh(f"cat {LIB}/games/{gid}/.lake/gamedata/level__{world}__{level}.json"))
    src = sh(f"cat '{LIB}/games/{gid}/{meta['module'].replace('.', '/')}.lean'")
    from diff_check import reference_solution
    return reference_solution(src, meta["statementName"])


def robo_reference(world, level):
    return reference(ROBO, world, level)


def installed_games():
    return sorted(sh(f"cd {LIB}/games && ls -d */*").split())


def first_level(gid):
    """Level 1 of the first world without prerequisites (by name)."""
    worlds = json.loads(sh(f"cat {LIB}/games/{gid}/.lake/gamedata/game.json"))["worlds"]
    targets = {e[1] for e in worlds["edges"]}
    return sorted(w for w in worlds["nodes"] if w not in targets)[0], 1


# types a tactic into the level's input and clicks Execute
TYPE_AND_EXECUTE = r"""(async (text) => {
  const input = document.querySelector('input[type=text], textarea, [contenteditable=true]')
  if (!input) return 'no input'
  input.focus()
  if (input.isContentEditable) document.execCommand('insertText', false, text)
  else { const set = Object.getOwnPropertyDescriptor(input.__proto__, 'value').set; set.call(input, text); input.dispatchEvent(new Event('input', {bubbles: true})) }
  await new Promise(r => setTimeout(r, 300))
  const btn = [...document.querySelectorAll('button')].find(b => /Execute/.test(b.innerText))
  if (!btn) return 'no button'; btn.click(); return 'clicked' })"""


def page_text(dt, url, lang):
    dt.eval(f"localStorage.setItem('i18nextLng','{lang}'); location.href='{url}'; true")
    time.sleep(7)
    dt = api(DevTools(S))
    return dt, dt.eval("document.body.innerText") or ""


def t_fresh():
    dt = api(launch(clear=True))
    lib_state("after first launch (eager bundles)")
    expect(not lean_procs(), "no Lean process before a game starts")
    st, iid = start(dt, NNG)
    phases, j = poll_phases(dt, iid)
    print("NNG phases:", phases)
    r = dt.eval(f"__t.check('{iid}', '{NNG}', 'Tutorial', 1, ['rfl'])")
    print("NNG check:", r)
    expect(r["completed"], "NNG Tutorial 1 completes")
    log = adb(S, "logcat", "-d", "-s", "LeanContent:*")
    print("lazy installs for NNG:", [l for l in log.splitlines() if "installing" in l])
    lib_state("after NNG")


def t_robo():
    dt = api(launch(clear=True))
    st, iid = start(dt, ROBO)
    expect(st == 201, "start returns 201 at once")
    phases, j = poll_phases(dt, iid)
    print("Robo phases:", phases)
    expect(any(p[0] == ("starting", "loading") for p in phases), "phase 'loading' while installing")
    lib_state("after Robo install")
    ref = robo_reference(*ROBO_L1)
    print("Robo Logo 1 reference:", ref)
    r = dt.eval(f"__t.check('{iid}', '{ROBO}', 'Logo', 1, {json.dumps(ref)})")
    print("Robo check ref:", r)
    expect(r["completed"], "Robo Logo 1 reference solution completes")
    r = dt.eval(f"__t.check('{iid}', '{ROBO}', 'Logo', 1, ['exact foo'])")
    expect(not r["completed"] and r["diagnostics"], "Robo wrong proof reports an error")
    print("lean processes:", lean_procs())
    # UI: open the level, type the solution, languages
    for lang in ["en", "de", "es", "ru", "zh"]:
        dt.eval(f"localStorage.setItem('i18nextLng','{lang}'); location.href='/g/hhu-adam/robo/logo/1'; true")
        time.sleep(8)
        dt = api(DevTools(S))
        txt = dt.eval("document.body.innerText") or ""
        shot(f"20-robo-{lang}")
        print(f"[{lang}]", txt[:160].replace("\n", " | "))
        expect("[Game]" not in txt and "Intro Logo" not in txt and len(txt) > 50, f"Robo text translated ({lang})")
    dt.eval("localStorage.setItem('i18nextLng','en'); location.href='/g/hhu-adam/robo/logo/1'; true")
    time.sleep(8)
    dt = DevTools(S)
    typed = dt.eval(TYPE_AND_EXECUTE + f"({json.dumps(ref[0])})")
    print("typed:", typed)
    time.sleep(10)
    shot("21-robo-solved")
    txt = dt.eval("document.body.innerText") or ""
    expect("Level completed" in txt, "Robo Logo 1 solved through the UI")
    imgs = dt.eval("Promise.all([...document.images].map(i => i.decode().then(() => [i.src.slice(-40), i.naturalWidth]).catch(() => [i.src.slice(-40), 0])))")
    print("images:", imgs)


def t_switch():
    dt = api(launch(clear=True))
    st1, r1 = start(dt, ROBO)
    st2, n1 = start(dt, NNG)
    st3, r2 = start(dt, ROBO)
    phases, j = poll_phases(dt, r2)
    print("last Robo instance phases:", phases)
    for iid, name in [(r1, "first Robo"), (n1, "NNG")]:
        s = dt.eval(f"__t.inst('{iid}')")
        expect(s["status"] == "exited", f"{name} instance is exited, not running")
    time.sleep(2)
    procs = lean_procs()
    print("lean processes:", procs)
    expect(len(procs) <= 2, "only the current instance has a Lean process (watchdog + worker)")
    r = dt.eval(f"__t.check('{r2}', '{ROBO}', 'Logo', 1, {json.dumps(robo_reference(*ROBO_L1))})")
    expect(r["completed"], "Robo check after switching")
    st, n2 = start(dt, NNG)
    r = dt.eval(f"__t.check('{n2}', '{NNG}', 'Tutorial', 1, ['rfl'])")
    expect(r["completed"], "NNG check after switching back")
    log = adb(S, "logcat", "-d", "-s", "LeanContent:*")
    expect(len([l for l in log.splitlines() if "installing" in l and ROBO in l]) == 1, "Robo installed once")


def t_concurrent():
    dt = api(launch(clear=True))
    res = dt.eval(f"""Promise.all([fetch('/api/data/{ROBO}/game').then(r => r.status), __t.start('{ROBO}')])""")
    print("prefetch + start:", res)
    iid = res[1][1]["id"]
    phases, j = poll_phases(dt, iid)
    print("phases:", phases)
    r = dt.eval(f"__t.check('{iid}', '{ROBO}', 'Logo', 1, {json.dumps(robo_reference(*ROBO_L1))})")
    expect(r["completed"], "Robo check after concurrent prefetch and start")
    log = adb(S, "logcat", "-d", "-s", "LeanContent:*")
    installs = [l for l in log.splitlines() if "installing" in l and ROBO in l]
    print(installs)
    expect(len(installs) == 1, "one install for prefetch + start")


def t_interrupt():
    dt = api(launch(clear=True))
    # kill the app the moment a journal appears (files are being moved into place)
    watcher = subprocess.Popen(["sudo", "docker", "exec", "redroid", "sh", "-c",
        f"while ! ls {LIB}/.bundles/*.journal >/dev/null 2>&1; do :; done; "
        f"ls {LIB}/.bundles/; kill -9 $(pidof {PKG})"], stdout=subprocess.PIPE, text=True)
    start(dt, ROBO)
    out, _ = watcher.communicate(timeout=600)
    print("killed during promotion; .bundles was:", out.split())
    journals = [f for f in out.split() if f.endswith(".journal")]
    expect(len(journals) == 1, "a journal existed when the app was killed")
    print("after kill:", sh(f"ls {LIB}/.bundles; ls {LIB}/.staging 2>/dev/null | head -3"))
    dt = api(launch())
    left = sh(f"ls {LIB}/.bundles")
    print("after relaunch:", left.split())
    expect(not any(f.endswith(".journal") for f in left.split()), "recovery removed the journal")
    st, iid = start(dt, ROBO)
    phases, j = poll_phases(dt, iid)
    print("phases:", phases)
    r = dt.eval(f"__t.check('{iid}', '{ROBO}', 'Logo', 1, {json.dumps(robo_reference(*ROBO_L1))})")
    expect(r["completed"], "Robo works after an interrupted install")
    consistent("after the interrupted install")


def ui_nodes():
    adb(S, "shell", "uiautomator", "dump", "/sdcard/ui.xml")
    return list(ET.fromstring(adb(S, "shell", "cat", "/sdcard/ui.xml")).iter("node"))


def library_theorem_refused(dt, iid, gid, world, level):
    """A core theorem no game allows (`Nat.le_refl`) is refused by the game server's inventory
    check, which only applies to constants that are theorems in the environment."""
    r = dt.eval(f"__t.check('{iid}', '{gid}', '{world}', {level}, ['have := @Nat.le_refl'])")
    return any("'Nat.le_refl'" in d and ("not available" in d or "not unlocked" in d or "disabled" in d)
               for d in r.get("diagnostics") or [])


def records_of_new(new, label):
    """Every bundle record names a bundle of NEW with the same SHA-256."""
    new_idx = apk_index(new)
    names = sh(f"ls {LIB}/.bundles").split()
    records = {n[:-len(".json")]: json.loads(sh(f"cat {LIB}/.bundles/{n}"))["sha256"]
               for n in names if n.endswith(".json")}
    stale = sorted(b for b, sha in records.items() if new_idx.get(b) != sha)
    expect(not stale, f"every bundle record is a bundle of NEW ({label}; stale: {stale})")


def apk_index(apk):
    """bundle file -> SHA-256, from the APK's content index"""
    with zipfile.ZipFile(apk) as z:
        return {b["file"]: b["sha256"] for b in json.loads(z.read("assets/content/index.json"))["bundles"]}


def consistent(label):
    """Every file under lib/ belongs to exactly one installed bundle record, and vice versa."""
    names = sh(f"ls {LIB}/.bundles").split()
    listed = []
    for n in names:
        if n.endswith(".json"):
            listed += json.loads(sh(f"cat {LIB}/.bundles/{n}"))["files"]
    on_disk = set(sh(f"cd {LIB} && find . -type f ! -path './.bundles/*' | sed 's|^./||'").split("\n")) - {""}
    ok = len(listed) == len(set(listed)) and set(listed) == on_disk and not [n for n in names if not n.endswith(".json")]
    print(f"{label}: {len(on_disk)} files on disk, {len(listed)} in {len([n for n in names if n.endswith('.json')])} records")
    expect(ok, f"files match the bundle records ({label})")


def t_upgrade_interrupted(old, new):
    adb(S, "uninstall", PKG, check=False)
    print(adb(S, "install", old).strip())
    dt = api(launch())
    watcher = subprocess.Popen(["sudo", "docker", "exec", "redroid", "sh", "-c",
        f"while ! ls {LIB}/.bundles/*.journal >/dev/null 2>&1; do :; done; "
        f"ls {LIB}/.bundles/; kill -9 $(pidof {PKG})"], stdout=subprocess.PIPE, text=True)
    start(dt, ROBO)
    out, _ = watcher.communicate(timeout=600)
    journals = [f[:-len(".journal")] for f in out.split() if f.endswith(".journal")]
    expect(bool(journals), "killed while a journal existed")
    old_idx, new_idx = apk_index(old), apk_index(new)
    for b in journals:
        print(f"interrupted: {b}:", "unchanged in NEW" if new_idx.get(b) == old_idx.get(b) else
              "changed in NEW" if b in new_idx else "not in NEW")
    print(adb(S, "install", "-r", new).strip())
    dt = api(launch())
    names = sh(f"ls {LIB}/.bundles").split()
    expect(not any(n.endswith(".journal") for n in names), "recovery removed the journal")
    records_of_new(new, "after upgrade")
    consistent("after upgrade")
    st, iid = start(dt, ROBO)
    phases, j = poll_phases(dt, iid)
    print("phases:", phases)
    r = dt.eval(f"__t.check('{iid}', '{ROBO}', 'Logo', 1, {json.dumps(robo_reference(*ROBO_L1))})")
    expect(r["completed"], "Robo works after the interrupted install and upgrade")
    st, iid = start(dt, NNG)
    r = dt.eval(f"__t.check('{iid}', '{NNG}', 'Tutorial', 1, ['rfl'])")
    expect(r["completed"], "NNG works after the upgrade")
    consistent("after reinstalling Robo")


def kill_at_log(pattern, timeout=600):
    """Kills the app (SIGKILL) as soon as its log shows `pattern`; returns the .bundles listing."""
    t0 = time.time()
    while time.time() - t0 < timeout:
        if pattern in adb(S, "logcat", "-d", "-s", "LeanContent:*"):
            listing = sh(f"ls {LIB}/.bundles")
            sh(f"kill -9 $(pidof {PKG})")
            time.sleep(1)
            return listing.split()
        time.sleep(0.2)
    sys.exit(f"timeout waiting for '{pattern}'")


def start_activity():
    adb(S, "logcat", "-c")
    adb(S, "shell", "am", "start", "-n", f"{PKG}/.MainActivity")


def wait_up(timeout=600):
    t0 = time.time()
    while "webview_devtools_remote" not in adb(S, "shell", "cat", "/proc/net/unix"):
        if time.time() - t0 > timeout:
            sys.exit("timeout waiting for the WebView")
        time.sleep(0.5)
    time.sleep(3)
    return api(DevTools(S))


def t_record_kill():
    adb(S, "shell", "am", "force-stop", PKG)
    adb(S, "shell", "pm", "clear", PKG)
    set_hooks({"afterRecord": 8000})
    start_activity()
    listing = kill_at_log("pause afterRecord")
    journals = [f.removesuffix(".journal") for f in listing if f.endswith(".journal")]
    print("killed after the record of", journals)
    expect(len(journals) == 1 and journals[0] + ".json" in listing, "record and journal both present")
    set_hooks(None)
    dt = api(launch())
    names = sh(f"ls {LIB}/.bundles").split()
    expect(journals[0] + ".json" in names and not any(n.endswith(".journal") for n in names),
           "the finished bundle's record is kept, the journal removed")
    reinstalled = [l for l in adb(S, "logcat", "-d", "-s", "LeanContent:*").splitlines()
                   if "installed " + journals[0] in l]
    expect(not reinstalled, "the finished bundle was not installed again")
    consistent("after recovery")
    st, iid = start(dt, NNG)
    r = dt.eval(f"__t.check('{iid}', '{NNG}', 'Tutorial', 1, ['rfl'])")
    expect(r["completed"], "NNG works")


def t_rollback_kill():
    adb(S, "shell", "am", "force-stop", PKG)
    adb(S, "shell", "pm", "clear", PKG)
    set_hooks({"beforePromote": 8000})
    start_activity()
    listing = kill_at_log("pause beforePromote")
    expect(any(f.endswith(".journal") for f in listing), "killed during promotion (journal present)")
    set_hooks({"duringRollback": 8000})
    start_activity()
    listing = kill_at_log("pause duringRollback")
    expect(any(f.endswith(".journal") for f in listing), "killed during the rollback (journal still present)")
    set_hooks(None)
    dt = api(launch())
    names = sh(f"ls {LIB}/.bundles").split()
    expect(not any(n.endswith(".journal") for n in names), "the next start finished the recovery")
    consistent("after two interruptions")
    st, iid = start(dt, ROBO)
    phases, j = poll_phases(dt, iid)
    r = dt.eval(f"__t.check('{iid}', '{ROBO}', 'Logo', 1, {json.dumps(robo_reference(*ROBO_L1))})")
    expect(r["completed"], "Robo works")
    consistent("after Robo")


def recreate():
    """HOME then the launcher intent: with always_finish_activities the activity is destroyed
    and a new one created, in the same process."""
    pid = adb(S, "shell", "pidof", PKG).strip()
    adb(S, "shell", "input", "keyevent", "KEYCODE_HOME")
    time.sleep(1.5)
    adb(S, "shell", "am", "start", "-n", f"{PKG}/.MainActivity")
    time.sleep(1)
    return pid


def t_recreate():
    adb(S, "shell", "settings", "put", "global", "always_finish_activities", "1")
    try:
        adb(S, "shell", "am", "force-stop", PKG)
        adb(S, "shell", "pm", "clear", PKG)
        set_hooks({"beforePromote": 3000})
        start_activity()
        t0 = time.time()
        while "pause beforePromote" not in adb(S, "logcat", "-d", "-s", "LeanContent:*"):
            time.sleep(0.2)
            if time.time() - t0 > 120:
                sys.exit("no install started")
        pid = recreate()
        expect(adb(S, "shell", "pidof", PKG).strip() == pid, "same process after recreating during the first-launch install")
        dt = wait_up()
        log = adb(S, "logcat", "-d", "-s", "LeanContent:*", "ActivityTaskManager:I")
        expect("preparing the content failed" not in log, "no failure in the first-launch install")
        consistent("after recreation during the first-launch install")
        st, iid = start(dt, NNG)
        r = dt.eval(f"__t.check('{iid}', '{NNG}', 'Tutorial', 1, ['rfl'])")
        expect(r["completed"], "NNG works")
        # Robo's install, interrupted by recreation (the old activity's Lean instance is stopped)
        adb(S, "logcat", "-c")
        dt.eval(f"__t.start('{ROBO}')")
        t0 = time.time()
        while "pause beforePromote" not in adb(S, "logcat", "-d", "-s", "LeanContent:*"):
            time.sleep(0.2)
            if time.time() - t0 > 120:
                sys.exit("no Robo install started")
        pid = recreate()
        expect(adb(S, "shell", "pidof", PKG).strip() == pid, "same process after recreating during Robo's install")
        dt = wait_up()
        st, iid = start(dt, ROBO)
        phases, j = poll_phases(dt, iid)
        print("phases:", phases)
        r = dt.eval(f"__t.check('{iid}', '{ROBO}', 'Logo', 1, {json.dumps(robo_reference(*ROBO_L1))})")
        expect(r["completed"], "Robo works after recreation during its install")
        time.sleep(2)
        expect(len(lean_procs()) <= 2, "no Lean process left from the destroyed activity")
        consistent("after recreation during Robo's install")
    finally:
        adb(S, "shell", "settings", "put", "global", "always_finish_activities", "0")
        set_hooks(None)


def t_all_games():
    dt = api(launch(clear=True))
    lib_state("after first launch (eager bundles)")
    for gid in installed_games():
        print(f"== {gid}")
        world, level = first_level(gid)
        ref = reference(gid, world, level)
        st, iid = start(dt, gid)
        phases, j = poll_phases(dt, iid)
        print("phases:", phases)
        expect(st == 201 and j is not None and j["status"] == "running", f"{gid}: Lean starts")
        r = dt.eval(f"__t.check('{iid}', '{gid}', '{world}', {level}, {json.dumps(ref)})")
        print(f"{world} {level} reference {ref}: {r}")
        expect(bool(ref) and r["completed"], f"{gid}: {world} {level} reference solution completes")
        w = dt.eval(f"__t.check('{iid}', '{gid}', '{world}', {level}, ['exact foo'])")
        expect(not w["completed"] and bool(w["diagnostics"]), f"{gid}: a wrong proof reports an error")
        expect(library_theorem_refused(dt, iid, gid, world, level),
               f"{gid}: a library theorem the level does not allow is refused")
        tile = json.loads(sh(f"cat {LIB}/games/{gid}/.lake/gamedata/game.json")).get("tile") or {}
        texts = {}
        for lang in ["en"] + sorted(set(tile.get("languages") or []) - {"en"}):
            dt, texts[lang] = page_text(dt, f"/g/{gid}", lang)
            shot(f"30-{gid.replace('/', '_')}-{lang}")
            print(f"[{lang}]", texts[lang][:140].replace("\n", " | "))
            expect(len(texts[lang]) > 50 and "[Game]" not in texts[lang], f"{gid}: page renders ({lang})")
            if lang != "en":
                expect(texts[lang] != texts["en"], f"{gid}: page translated ({lang})")
        dt = api(DevTools(S))
    lib_state("after all games")
    consistent("after all games")
    print(sh(f"du -sm {LIB}"))


WORLD_MAP = r"""(() => {
  const svg = [...document.querySelectorAll('svg')].find(s => s.querySelector('foreignObject'))
  if (!svg) return null
  const vb = svg.viewBox.baseVal
  const worlds = [...svg.children].filter(c => c.tagName === 'g').map(g => {
    const c = g.querySelector('circle'), l = g.querySelector('foreignObject')
    return {x: +c.getAttribute('cx'), y: +c.getAttribute('cy'), r: +c.getAttribute('r'),
            circles: [...g.querySelectorAll('circle')].map(e => [+e.getAttribute('cx'), +e.getAttribute('cy')]),
            label: [+l.getAttribute('x'), +l.getAttribute('y')], title: l.textContent.trim()}
  })
  const box = svg.getBoundingClientRect()
  return {vb: [vb.x, vb.y, vb.width, vb.height], worlds,
          visible: box.width > 0 && box.height > 0 && (!svg.checkVisibility || svg.checkVisibility()),
          lines: [...svg.children].filter(c => c.tagName === 'line').length,
          links: [...svg.querySelectorAll('a')].map(a => a.getAttribute('href'))}
})()"""

CLICK_LINK = r"""((href) => {
  const a = [...document.querySelectorAll('svg a')].find(a => a.getAttribute('href') === href)
  if (!a) return 'no link'
  a.dispatchEvent(new MouseEvent('click', {bubbles: true, cancelable: true, button: 0}))
  return 'clicked' })"""

CLICK_START = r"""(() => {
  const b = [...document.querySelectorAll('button, a')].find(e => (e.textContent || '').trim() === 'Start')
  if (!b) return null
  const href = b.getAttribute('href')
  b.dispatchEvent(new MouseEvent('click', {bubbles: true, cancelable: true, button: 0}))
  return href || 'button' })()"""


def t_world_map():
    """Every game's world map, as a new player sees it (clear data: no progress). The game's
    introduction covers the map on a phone; its Start button shows the map. The map has one world
    per world of the game and one line per edge, laid out top-down with every world and level
    inside the drawing, worlds at least 200 units apart (dagre's and klay's spacing). Level 1 of
    the first world opens the world's introduction (unread), whose Start button opens level 1."""
    dt = api(launch(clear=True))
    for gid in installed_games():
        print(f"== {gid}")
        graph = json.loads(sh(f"cat {LIB}/games/{gid}/.lake/gamedata/game.json"))["worlds"]
        ids = list(graph["nodes"])
        tag = gid.replace('/', '_')
        dt.eval(f"localStorage.setItem('i18nextLng','en'); location.href='/g/{gid}'; true")
        time.sleep(7)
        dt = api(DevTools(S))
        print("game intro start:", dt.eval(CLICK_START))
        time.sleep(2)
        m = dt.eval(WORLD_MAP)
        shot(f"40-{tag}-map")
        expect(m is not None and m["visible"], f"{gid}: world map shown after the introduction")
        if m is None:
            continue
        pos = dict(zip(ids, m["worlds"]))
        print(f"{len(m['worlds'])} worlds, {m['lines']} lines, viewBox {[round(v) for v in m['vb']]}:",
              {w: (round(p["x"]), round(p["y"])) for w, p in pos.items()})
        expect(len(m["worlds"]) == len(ids) and m["lines"] == len(graph["edges"]),
               f"{gid}: {len(ids)} worlds and {len(graph['edges'])} paths drawn")
        expect(all(pos[t]["y"] > pos[s]["y"] for s, t in graph["edges"]),
               f"{gid}: every world below the worlds it depends on")
        x0, y0, w, h = m["vb"]
        inside = all(x0 <= x <= x0 + w and y0 <= y <= y0 + h
                     for p in m["worlds"] for x, y in p["circles"])
        expect(inside, f"{gid}: every world and level inside the drawing")
        d = min((((a["x"] - b["x"]) ** 2 + (a["y"] - b["y"]) ** 2) ** 0.5
                 for i, a in enumerate(m["worlds"]) for b in m["worlds"][i + 1:]), default=1e9)
        print(f"closest worlds {d:.0f} apart")
        expect(d >= 200, f"{gid}: worlds at least 200 apart")
        world = first_level(gid)[0]
        intro = f"/g/{gid}/{world}".lower()
        expect(intro in m["links"], f"{gid}: level 1 of {world} links to the world's introduction")
        print("click:", dt.eval(CLICK_LINK + f"({json.dumps(intro)})"))
        time.sleep(4)
        dt = api(DevTools(S))
        path = dt.eval("location.pathname")
        shot(f"41-{tag}-intro")
        expect(path == intro, f"{gid}: the map opens the introduction of {world} ({path})")
        start = dt.eval(CLICK_START)
        print("world intro start:", start)
        time.sleep(6)
        dt = api(DevTools(S))
        path = dt.eval("location.pathname")
        has_input = dt.eval("!!document.querySelector('input[type=text], textarea, [contenteditable=true]')")
        shot(f"42-{tag}-level")
        expect(start == intro + "/1" and path == intro + "/1" and has_input,
               f"{gid}: its Start button opens level 1 ({path})")


GOAL_STATE = r"""(() => {
  const ta = document.querySelector('textarea')
  const tabs = [...document.querySelectorAll('button')].map(b => b.innerText.trim())
    .filter(t => /^(Active Goal|Goal \d+)$/.test(t))
  return {disabled: ta ? ta.disabled : null, value: ta ? ta.value : null, tabs,
          solved: (document.body.innerText.match(/Intermediate goal solved/g) || []).length} })()"""

CLICK_NTH = r"""((label, n) => {
  const bs = [...document.querySelectorAll('button, a')]
    .filter(b => b.innerText.trim() === label || b.title === label)
  const b = bs.at(n)
  if (!b) return 'no ' + label + ' ' + n
  b.dispatchEvent(new MouseEvent('click', {bubbles: true, cancelable: true, button: 0}))
  return 'clicked' })"""

CLEAR_INPUT = r"""(() => { const ta = document.querySelector('textarea')
  const set = Object.getOwnPropertyDescriptor(ta.__proto__, 'value').set
  set.call(ta, ''); ta.dispatchEvent(new Event('input', {bubbles: true})); return true })()"""


def t_goal_tabs():
    """The goal tabs (clear data). Robo Babylon 5, a command that leaves several goals: the input
    is enabled on the active goal and disabled while another goal of the current step is shown
    (commands apply to the first goal, as in the official client), and clicking a hypothesis
    inserts it only then; the tabs of an older step do not disable it; it is enabled again after
    a new result, after going to the Raw mask and back, and on another level. NNG Addition 1:
    a command that solves one of two goals shows "Intermediate goal solved! 🎉"."""
    dt = api(launch(clear=True))
    st, iid = start(dt, ROBO)
    poll_phases(dt, iid)

    def state():
        s = api_eval("GOAL_STATE")
        print(s)
        return s

    def api_eval(name, *args):
        js = {"GOAL_STATE": GOAL_STATE, "CLEAR_INPUT": CLEAR_INPUT}.get(name)
        if js is not None:
            return dt.eval(js)
        return dt.eval(CLICK_NTH + f"({json.dumps(args[0])}, {args[1]})")

    def click(label, n=-1):
        print("click", label, n, api_eval("CLICK", label, n))
        time.sleep(1.5)

    def type_cmd(text):
        print("typed:", dt.eval(TYPE_AND_EXECUTE + f"({json.dumps(text)})"))
        time.sleep(8)

    dt.eval(f"localStorage.setItem('i18nextLng','en'); location.href='/g/{ROBO}/babylon/5'; true")
    time.sleep(8)
    dt = DevTools(S)
    type_cmd("trans ∑ i ∈ { i ∈ I | Even i}, 2")
    s = state()
    expect(s["tabs"][-2:] == ["Active Goal", "Goal 2"] and s["disabled"] is False,
           "several goals, input enabled on the active goal")
    api_eval("CLEAR_INPUT")
    click("Insert 'I'")
    expect("I" in (state()["value"] or ""), "a hypothesis is inserted on the active goal")
    api_eval("CLEAR_INPUT")
    click("Goal 2")
    shot("50-goal2-selected")
    expect(state()["disabled"] is True, "input disabled while Goal 2 is shown")
    click("Insert 'I'")
    expect((state()["value"] or "") == "", "no insertion while Goal 2 is shown")
    click("Active Goal")
    expect(state()["disabled"] is False, "input enabled again on the active goal")

    type_cmd("symm")
    s = state()
    expect(s["tabs"].count("Active Goal") >= 3 and s["disabled"] is False, "a second step with several goals")
    click("Goal 2", 0)  # the older step's tab
    expect(state()["disabled"] is False, "the tabs of an older step do not disable the input")

    click("Goal 2")
    expect(state()["disabled"] is True, "disabled while the current step's Goal 2 is shown")
    click("Choose the interface")
    click("Raw code")
    click("Choose the interface")
    click("Typewriter")
    time.sleep(4)
    expect(state()["disabled"] is False, "after the Raw mask and back: the first goal, input enabled")

    click("Goal 2")
    expect(state()["disabled"] is True, "disabled again on Goal 2")
    print("previous level:", dt.eval(r"""(() => {
      const a = [...document.querySelectorAll('a')].find(a => /\/babylon\/4$/.test(a.getAttribute('href') || ''))
      if (!a) return 'no link'
      a.dispatchEvent(new MouseEvent('click', {bubbles: true, cancelable: true, button: 0})); return 'clicked' })()"""))
    time.sleep(8)
    s = state()
    shot("51-other-level")
    expect(dt.eval("location.pathname").endswith("/babylon/4") and s["disabled"] is False,
           "on another level the input is enabled")

    dt = api(DevTools(S))
    st, iid = start(dt, NNG)
    poll_phases(dt, iid)
    dt.eval(f"location.href='/g/{NNG}/addition/1'; true")
    time.sleep(8)
    dt = DevTools(S)
    solved = False
    for step in reference(NNG, "Addition", 1):  # induction, then the base case is solved
        type_cmd(step)
        if state()["solved"] > 0:
            solved = True
            shot("52-intermediate-goal")
            break
    expect(solved, "\"Intermediate goal solved! 🎉\" after a command that solves one of two goals")


def t_errors():
    """Commands whose errors were lost (lost_errors.json), checked through the app: the last command
    has the error, once, there is no warning about `sorry`, and the level is not completed."""
    dt = api(launch(clear=True))
    cases = json.loads((Path(__file__).resolve().parent / "lost_errors.json").read_text())["cases"]
    for c in cases:
        gid, world, level, commands, error = c["game"], c["world"], c["level"], c["commands"], c["error"]
        st, iid = start(dt, gid)
        poll_phases(dt, iid)
        r = dt.eval(f"__t.check('{iid}', '{gid}', '{world}', {level}, {json.dumps(commands)})")
        print(gid, world, level, r.get("steps"), r.get("completed"))
        last = (r.get("steps") or [[]])[-1]
        expect(any(sev == 1 and error in msg for sev, msg in last), f"{gid} {world} {level}: {error}")
        expect(len({(sev, msg) for sev, msg in last}) == len(last),
               f"{gid} {world} {level}: no repeated messages")
        expect(not any("sorry" in msg for st in r.get("steps") or [] for _, msg in st),
               f"{gid} {world} {level}: no warning about `sorry`")
        expect(r.get("completed") is False, f"{gid} {world} {level}: not completed")


STOPPED = "Lean stopped checking the proof at this command or an earlier one"


def t_lost_retry():
    """A lost error, simulated (test hook `loseError`: the app removes Lean's error for
    `rw [zzz]` and counts the check as completed with warnings, as when Lean v4.36 loses an
    error), NNG Tutorial 2, clear data. The check reports that Lean stopped at the last command
    or an earlier one, also when more commands follow the one it stopped at, without a warning
    about `sorry`; in the game the command is marked failed and put back into the input, and
    the level is solved after correcting it."""
    dt = api(launch(clear=True, hooks={"loseError": "Unknown identifier `zzz`"}))
    st, iid = start(dt, NNG)
    poll_phases(dt, iid)
    ref = reference(NNG, "Tutorial", 2)
    print("reference:", ref)
    for commands in ([ref[0], "rw [zzz]"], ["rw [zzz]"] + ref):
        r = dt.eval(f"__t.check('{iid}', '{NNG}', 'Tutorial', 2, {json.dumps(commands)})")
        steps = r.get("steps") or [[]]
        print(commands, steps, r.get("completed"))
        expect(any(sev == 1 and STOPPED in msg for sev, msg in steps[-1]), f"{commands}: the error at the last command")
        expect(not any(sev == 1 for st in steps[:-1] for sev, _ in st), f"{commands}: no error elsewhere")
        expect(not any("sorry" in msg for st in steps for _, msg in st), f"{commands}: no warning about `sorry`")
        expect(r.get("completed") is False, f"{commands}: not completed")

    dt.eval(f"localStorage.setItem('i18nextLng','en'); location.href='/g/{NNG}/tutorial/2'; true")
    time.sleep(8)
    dt = DevTools(S)
    for text in [ref[0], "rw [zzz]"]:
        print("typed:", text, dt.eval(TYPE_AND_EXECUTE + f"({json.dumps(text)})"))
        time.sleep(8)
    shot("55-lost-error")
    txt = dt.eval("document.body.innerText") or ""
    value = dt.eval("(document.querySelector('textarea') || {}).value")
    print("input:", repr(value))
    expect(STOPPED in txt and "declaration uses" not in txt, "the game shows the error, not the warning about `sorry`")
    expect((value or "").strip() == "rw [zzz]", "the failed command is put back into the input")
    dt.eval(CLEAR_INPUT)
    for text in ref[1:]:
        print("typed:", text, dt.eval(TYPE_AND_EXECUTE + f"({json.dumps(text)})"))
        time.sleep(8)
    shot("56-lost-error-corrected")
    expect("Level completed" in (dt.eval("document.body.innerText") or ""), "solved after correcting the command")


def t_inventory_names():
    """Robo Babylon 5 (clear data), inventory, theorems, Set: Robo calls both `Set.subset_iff`
    and `Finset.subset_iff` "subset_iff"; they are shown by their full names."""
    dt = api(launch(clear=True))
    st, iid = start(dt, ROBO)
    poll_phases(dt, iid)
    dt.eval(f"localStorage.setItem('i18nextLng','en'); location.href='/g/{ROBO}/babylon/5'; true")
    time.sleep(8)
    dt = DevTools(S)
    for label in ["Open Inventory", "Theorems", "Set"]:
        print("click", label, dt.eval(CLICK_NTH + f"({json.dumps(label)}, -1)"))
        time.sleep(2)
    shot("53-inventory-set")
    names = dt.eval(r"""[...document.querySelectorAll('button')].map(b => b.innerText.trim())
      .filter(t => /subset_iff$/.test(t))""")
    print(names)
    expect("Set.subset_iff" in names and "Finset.subset_iff" in names and "subset_iff" not in names,
           "the two items called subset_iff are shown by their full names")


def t_copy():
    """Tapping monospaced text copies it (NNG Tutorial 1, clear data): the goal's expression and
    a hypothesis line are copied (the app logs each copy); a tap on a hypothesis name inserts it
    and copies nothing, and so does a tap on the input."""
    dt = api(launch(clear=True))
    st, iid = start(dt, NNG)
    poll_phases(dt, iid)
    dt.eval(f"localStorage.setItem('i18nextLng','en'); location.href='/g/{NNG}/tutorial/1'; true")
    time.sleep(8)
    dt = DevTools(S)

    def copies():
        return [l.split("copied ", 1)[1] for l in adb(S, "logcat", "-d", "-s", "LeanOffline:I").splitlines()
                if "copied " in l]

    def tap(js_find):
        r = dt.eval(f"""(() => {{ const el = ({js_find})
          if (!el) return 'not found'
          el.dispatchEvent(new MouseEvent('click', {{bubbles: true, cancelable: true, button: 0}}))
          return el.tagName }})()""")
        time.sleep(1.5)
        return r

    adb(S, "logcat", "-c")
    goal = "[...document.querySelectorAll('div.whitespace-pre-wrap')].filter(d => d.innerText.includes('37')).at(-1)"
    print("goal:", tap(goal + "?.firstChild?.nodeType === 1 ? " + goal + ".firstChild : " + goal))
    c = copies()
    print(c)
    expect(any(x.startswith(f"{len('37 * x + q = 37 * x + q')} ") for x in c), "the goal's expression is copied")
    print("hypothesis type:", tap("[...document.querySelectorAll('strong')].filter(s => s.innerText.includes('x')).at(-1)?.parentElement"))
    expect(len(copies()) == len(c) + 1, "a hypothesis line is copied")
    n = len(copies())
    dt.eval(CLEAR_INPUT)
    print("name:", tap("[...document.querySelectorAll('button')].filter(b => b.title === \"Insert 'x'\").at(-1)"))
    expect(len(copies()) == n and "x" in (dt.eval("document.querySelector('textarea').value") or ""),
           "a hypothesis name is inserted, not copied")
    print("input:", tap("document.querySelector('textarea')"))
    expect(len(copies()) == n, "a tap on the input copies nothing")
    shot("54-copied")


PANELS = "main.overflow-y-auto, .min-h-0.flex-1.overflow-y-auto, .h-full.overflow-y-auto"


def t_sideways():
    """A sideways drag does not pull the proof off the screen, even when something in it is wider
    than the screen (Robo Babylon 8, a 2000 px wide element put into the proof): no panel
    scrolls sideways (bridge.js). As a control, with sideways scrolling allowed again, the same
    drag moves a panel."""
    dt = api(launch())
    st, iid = start(dt, ROBO)
    poll_phases(dt, iid)
    dt.eval(f"localStorage.setItem('i18nextLng','en'); location.href='/g/{ROBO}/babylon/8'; true")
    time.sleep(8)
    dt = DevTools(S)
    print(dt.eval("""(() => { document.querySelector('.h-full.overflow-y-auto').insertAdjacentHTML('afterbegin',
      '<div style="width: 2000px; height: 40px"></div>'); return true })()"""))

    def drag():
        dt.eval(f"[...document.querySelectorAll({json.dumps(PANELS)})].forEach(e => e.scrollLeft = 0); true")
        adb(S, "shell", "input", "swipe", "600", "900", "100", "900", "600")
        time.sleep(1)
        return dt.eval(f"Math.max(...[...document.querySelectorAll({json.dumps(PANELS)})].map(e => e.scrollLeft), document.scrollingElement.scrollLeft)")

    moved = drag()
    print("scrolled sideways by", moved)
    shot("64-sideways")
    expect(moved == 0, "a sideways drag does not move the proof")
    dt.eval(f"""(() => {{ const s = document.createElement('style')
      s.textContent = {json.dumps(PANELS + " { overflow-x: auto !important }")}; document.head.appendChild(s); return true }})()""")
    control = drag()
    print("control: scrolled sideways by", control)
    expect(control > 0, "control: with sideways scrolling allowed, the same drag moves a panel")


def t_solve(gid):
    """Solves the first level of GID by typing its reference solution into the game UI (no data
    cleared): progress in GID, e.g. for save_roundtrip_test.py."""
    dt = api(launch())
    world, level = first_level(gid)
    ref = reference(gid, world, level)
    st, iid = start(dt, gid)
    poll_phases(dt, iid)
    dt.eval(f"localStorage.setItem('i18nextLng','en'); location.href='/g/{gid}/{world.lower()}/{level}'; true")
    time.sleep(8)
    dt = DevTools(S)
    for step in ref:
        print("typed:", step, dt.eval(TYPE_AND_EXECUTE + f"({json.dumps(step)})"))
        time.sleep(6)
    shot(f"31-{gid.replace('/', '_')}-solved")
    expect("Level completed" in (dt.eval("document.body.innerText") or ""),
           f"{gid}: {world} {level} solved through the UI")
    progress = dt.eval("localStorage.getItem('game_progress')") or ""
    expect(gid.split("/")[1] in progress.lower(), f"{gid}: progress saved")


def t_upgrade_full(old, new):
    adb(S, "uninstall", PKG, check=False)
    print(adb(S, "install", old).strip())
    launch()
    r = subprocess.run([sys.executable, "ui_test.py"], capture_output=True, text=True)
    print("ui_test (old):", [l for l in r.stdout.splitlines() if l.startswith("after rfl")][:1])
    dt = api(DevTools(S))
    for gid in [NNG, ROBO]:
        st, iid = start(dt, gid)
        phases, j = poll_phases(dt, iid)
        expect(j is not None and j["status"] == "running", f"old: {gid} installed and running")
    before = dt.eval("localStorage.getItem('game_progress')")
    old_records = set(sh(f"ls {LIB}/.bundles").split())
    consistent("old, NNG and Robo installed")
    lib_state("old")
    print(adb(S, "install", "-r", new).strip())
    dt = api(launch())
    after = dt.eval("localStorage.getItem('game_progress')")
    expect(bool(before) and json.loads(after or "null") == json.loads(before), "progress preserved")
    new_records = set(sh(f"ls {LIB}/.bundles").split())
    print("records kept from old:", sorted(old_records & new_records))
    records_of_new(new, "after upgrade")
    consistent("after upgrade")
    lib_state("after upgrade")
    st, iid = start(dt, NNG)
    r = dt.eval(f"__t.check('{iid}', '{NNG}', 'Tutorial', 1, ['rfl'])")
    expect(r["completed"], "NNG works after the upgrade")
    st, iid = start(dt, ROBO)
    phases, j = poll_phases(dt, iid)
    print("Robo phases after upgrade:", phases)
    r = dt.eval(f"__t.check('{iid}', '{ROBO}', 'Logo', 1, {json.dumps(robo_reference(*ROBO_L1))})")
    expect(r["completed"], "Robo works after the upgrade")
    expect(library_theorem_refused(dt, iid, ROBO, "Logo", 1),
           "Robo refuses a library theorem the level does not allow after the upgrade")
    consistent("after Robo")
    for gid in installed_games():
        if gid in (NNG, ROBO):
            continue
        world, level = first_level(gid)
        st, iid = start(dt, gid)
        phases, j = poll_phases(dt, iid)
        r = dt.eval(f"__t.check('{iid}', '{gid}', '{world}', {level}, {json.dumps(reference(gid, world, level))})")
        expect(r["completed"], f"{gid} works after the upgrade")
    consistent("after all games")


def t_storage():
    dt = api(launch(clear=True))
    free = int(sh("df -k /data | tail -1").split()[3]) * 1024
    keep = 200 * 1024 * 1024  # less than Robo's lazy libraries need
    sh(f"fallocate -l {free - keep} /data/filler")
    print("free after filling:", sh("df -h /data | tail -1").strip())
    dt.eval("location.href='/g/hhu-adam/robo/logo/1'; true")
    time.sleep(6)
    found = None
    for _ in range(30):
        for n in ui_nodes():
            if "Not enough free storage" in n.get("text", ""):
                found = n.get("text")
        if found:
            break
        time.sleep(1)
    shot("22-storage-dialog")
    print("dialog:", found)
    expect(found is not None, "insufficient-storage dialog shown")
    # NNG still works
    dt = api(DevTools(S))
    st, iid = start(dt, NNG)
    r = dt.eval(f"__t.check('{iid}', '{NNG}', 'Tutorial', 1, ['rfl'])")
    expect(r["completed"], "NNG works while Robo could not be installed")
    sh("rm -f /data/filler")
    dt.eval("location.href='/g/hhu-adam/robo/logo/1'; true")
    time.sleep(3)
    # the dialog from before may still be up, or show again: Retry reloads and installs
    for _ in range(10):
        nodes = ui_nodes()
        b = [n for n in nodes if n.get("text", "").upper() == "RETRY"]
        if b:
            x1, y1, x2, y2 = map(int, re.findall(r"\d+", b[0].get("bounds")))
            adb(S, "shell", "input", "tap", str((x1 + x2) // 2), str((y1 + y2) // 2))
            print("tapped Retry")
            break
        time.sleep(1)
    time.sleep(5)
    dt = api(DevTools(S))
    st, iid = start(dt, ROBO)
    phases, j = poll_phases(dt, iid)
    print("phases after freeing space:", phases)
    r = dt.eval(f"__t.check('{iid}', '{ROBO}', 'Logo', 1, {json.dumps(robo_reference(*ROBO_L1))})")
    expect(r["completed"], "Robo works after freeing space")


if __name__ == "__main__":
    {"fresh": t_fresh, "robo": t_robo, "switch": t_switch, "concurrent": t_concurrent,
     "interrupt": t_interrupt, "storage": t_storage, "record-kill": t_record_kill,
     "rollback-kill": t_rollback_kill, "recreate": t_recreate,
     "upgrade-interrupted": t_upgrade_interrupted, "all-games": t_all_games,
     "upgrade-full": t_upgrade_full, "solve": t_solve, "world-map": t_world_map,
     "goal-tabs": t_goal_tabs, "errors": t_errors, "lost-retry": t_lost_retry,
     "inventory-names": t_inventory_names, "copy": t_copy, "sideways": t_sideways}[sys.argv[1]](*sys.argv[2:])
    print("FAILED:" if failed else "all expectations met", failed if failed else "")
    sys.exit(1 if failed else 0)
