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
  multigame_test.py fail-retry APK  clear data; the first-launch install fails in the first
                                 eager bundle of APK (the installed one) while others are
                                 extracted: nothing staged or half-promoted is left; Retry, in the
                                 same process, installs everything
  (these four need a test build: pauses and failures come from files/test-hooks.json)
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
  multigame_test.py catalog [GAMES_JSON]  clear data; the list of games: each group a panel of
                                 its own colour with its games, under its numbered title, which
                                 stays at the top while they scroll by (English, German); the
                                 games in the order of GAMES_JSON's catalog (content/games.json)
                                 if given
  multigame_test.py goal-tabs    clear data; Robo Babylon 5 with several goals: the input is
                                 disabled while another goal than the first is shown (older
                                 steps, insertion, Raw mask, other level); NNG: the message
                                 "Intermediate goal solved"
  multigame_test.py errors       clear data; commands whose errors Lean lost (ambiguous tactic
                                 syntax) or games feared lost (`have`'s proof) report them
  multigame_test.py lost-retry   clear data; a lost error simulated (test hook): the app reports
                                 that Lean stopped; correcting the command in the game works
  multigame_test.py inventory-names  clear data; Robo's two "subset_iff" by their full names
  multigame_test.py inventory-insert  clear data; the inventory's arrow inserts the shortest name
                                 the level resolves (Logic or_inl, Robo's two subset_iff)
  multigame_test.py inventory-docs  clear data; a theorem a level's text names is in its
                                 inventory, with its doc (KnK 2/3; en, ru), and completes it
  multigame_test.py truth-tables clear data; Knights and Knaves' truth table (en, ru), lines, scrolls
  multigame_test.py logic-solutions  clear data; a Logic conclusion's solution, pasted, works
  multigame_test.py logic-translations  clear data; Logic in Russian: the poem, Mafia (ru, uk)
  multigame_test.py copy         clear data; tapping monospaced text copies it
  multigame_test.py sideways     a sideways drag does not pull the proof off the screen
  multigame_test.py lost-instance  Lean killed, then stopped as when idle: a command still gets its
                                 result, Lean starts again by itself, no error shown
  multigame_test.py crash-loop   Lean killed three times: no automatic start; the page says why and
                                 its button starts Lean again
  multigame_test.py worker-crash a worker killed while loading a level: checked again, no error
  multigame_test.py level-switch Robo levels back and forth, a command on each visit: same imports
                                 quick; other imports (Cantor 1, 2) work; at most two workers
  multigame_test.py prepare      a world's first level, and the next level, loaded ahead of time
  multigame_test.py timeout      a check past the timeout (test hooks): 504 with "Check again", its
                                 Lean processes gone, the next levels work on a new instance
  multigame_test.py single-doc   test hook maxDocs 1: back and forth works with one worker, same
                                 imports still quick
  multigame_test.py trim         Android reports low memory: documents opened ahead of time, then
                                 all but the current one, are closed; checks go on
  multigame_test.py loading-view while a level loads: introduction, statement, input saying so
  multigame_test.py fence        Robo's funext documentation: its code blocks end where they should
  multigame_test.py docs         the inventory's Mathlib links open the offline documentation: tactic
                                 and theorem anchors, find, search, MathJax, pages that are not
                                 included; back returns to the level as it was
  multigame_test.py resume       the app opens on the last page after a force stop, a kill in the
                                 background and an update that removed it; rotation and a Lean
                                 gone in the background keep the page
  multigame_test.py solve GAME   (data kept) solve GAME's first level through the UI: progress
                                 for progress tests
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
LOGIC, KNK = "trequetrum/lean4game-logic", "jadabouhawili/knightsandknaves-lean4game"
# Logic IffIntro 5: the conclusion's long solution (content/patches/lean4game-logic)
LOGIC_IFF5_LONG = """exact ⟨
  λh₃ ↦ have ⟨a,c,np⟩ := h2.mp (
    λh₄ ↦ h₃ (λ⟨hl₅,hr₅⟩ l ↦ h₄ ⟨
      λa ↦ or_elim
        (hl₅ a)
        or_inl
        (imp_trans h1.mpr ≫ or_inr)
    ,
      λ_ ↦ hr₅ (or_inl l)
    ⟩ (h1.mp l))
  )
  ⟨a, c, h1.mp ≫ np⟩
,
  λ⟨a,c,nl⟩ _ ↦ false_elim (
    h2.mpr
      ⟨a, c, h1.mpr ≫ nl⟩
      λ_ _ ↦ c
  )
⟩
"""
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
    # kill as soon as a journal shows (the pid looked up before: a small bundle's journal can be
    # gone by then), and list the bundles after the kill, what the next start finds
    watcher = subprocess.Popen(["sudo", "docker", "exec", "redroid", "sh", "-c",
        f"p=$(pidof {PKG}); while ! ls {LIB}/.bundles/*.journal >/dev/null 2>&1; do :; done; "
        f"kill -9 $p; ls {LIB}/.bundles/"], stdout=subprocess.PIPE, text=True)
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
    # Kill the app as soon as a journal shows, and list the bundles after the kill: what the next
    # start finds. A small bundle can finish between the two, and then the kill interrupted
    # nothing; that is a miss of the test, not of the app, so it starts over (at most 5 times).
    for attempt in range(5):
        adb(S, "uninstall", PKG, check=False)
        print(adb(S, "install", old).strip())
        dt = api(launch())
        watcher = subprocess.Popen(["sudo", "docker", "exec", "redroid", "sh", "-c",
            f"p=$(pidof {PKG}); while ! ls {LIB}/.bundles/*.journal >/dev/null 2>&1; do :; done; "
            f"kill -9 $p; ls {LIB}/.bundles/"], stdout=subprocess.PIPE, text=True)
        start(dt, ROBO)
        out, _ = watcher.communicate(timeout=600)
        journals = [f[:-len(".journal")] for f in out.split() if f.endswith(".journal")]
        print(f"attempt {attempt + 1}: journals when killed: {journals}")
        if journals:
            break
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


def t_fail_retry(apk):
    with zipfile.ZipFile(apk) as z:
        index = json.loads(z.read("assets/content/index.json"))
    eager = [b["file"] for b in index["bundles"] if b["eager"]]
    adb(S, "shell", "am", "force-stop", PKG)
    adb(S, "shell", "pm", "clear", PKG)
    set_hooks({"failExtract": eager[0]})
    start_activity()
    t0 = time.time()
    while "preparing the content failed" not in (log := adb(S, "logcat", "-d", "-s", "LeanContent:*")):
        time.sleep(0.5)
        if time.time() - t0 > 300:
            sys.exit("the install did not fail")
    pid = adb(S, "shell", "pidof", PKG).strip()
    staged = re.search(r"install failed; recovering \(staged: (\d+)\)", log)
    print("failed in", eager[0], "; staged when it failed:", staged and staged.group(1))
    expect(staged is not None and int(staged.group(1)) > 0, "other bundles were staged when the install failed")
    names = sh(f"ls {LIB}/.bundles 2>/dev/null").split()
    expect(not sh(f"ls -A {LIB}/.staging 2>/dev/null").strip(), "nothing left in the staging directory")
    expect(not any(n.endswith((".journal", ".tmp")) for n in names), "no journal left")
    consistent("after the failed install")
    set_hooks(None)
    adb(S, "logcat", "-c")
    for _ in range(30):
        b = [n for n in ui_nodes() if n.get("text", "").upper() == "RETRY"]
        if b:
            x1, y1, x2, y2 = map(int, re.findall(r"\d+", b[0].get("bounds")))
            adb(S, "shell", "input", "tap", str((x1 + x2) // 2), str((y1 + y2) // 2))
            print("tapped Retry")
            break
        time.sleep(1)
    else:
        expect(False, "Retry shown")
    dt = wait_up()
    expect(adb(S, "shell", "pidof", PKG).strip() == pid, "the retry ran in the same process")
    names = set(sh(f"ls {LIB}/.bundles").split())
    expect(all(f + ".json" in names for f in eager), f"every eager bundle installed ({len(eager)})")
    expect(sum("test hook: failExtract" in l for l in adb(S, "logcat", "-d", "-s", "LeanContent:*").splitlines()) == 0,
           "the hook failed only the first attempt")
    consistent("after Retry")
    st, iid = start(dt, NNG)
    r = dt.eval(f"__t.check('{iid}', '{NNG}', 'Tutorial', 1, ['rfl'])")
    expect(r["completed"], "NNG works")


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


CATALOG = r"""(() => {
  const gameOf = e => (e.querySelector('a[href*="g/"]')?.getAttribute('href') || '').replace(/^.*g\//, '').toLowerCase()
  if (!document.querySelector('article')) return null
  return {
    games: [...document.querySelectorAll('article')].map(gameOf),
    groups: [...document.querySelectorAll('[data-group]')].map(g => {
      const title = g.querySelector('h2'), bar = title?.parentElement
      return {group: g.dataset.group, title: title?.textContent.trim(), number: bar?.querySelector('span')?.textContent.trim(),
              text: g.querySelector(':scope > p')?.textContent.trim(), games: [...g.querySelectorAll('article')].map(gameOf),
              background: getComputedStyle(g).backgroundColor, barBackground: bar && getComputedStyle(bar).backgroundColor,
              position: bar && getComputedStyle(bar).position}
    })}
})()"""
# scrolls the list so that the middle of a group is at its top; where its title then is
MIDDLE = r"""(group => {
  const g = document.querySelector(`[data-group="${group}"]`), main = document.querySelector('main')
  const bar = g.querySelector('h2').parentElement
  main.scrollTop += g.getBoundingClientRect().top - main.getBoundingClientRect().top + g.offsetHeight / 2
  return new Promise(r => setTimeout(() => r({title: bar.getBoundingClientRect().top, top: main.getBoundingClientRect().top}), 700))
})"""
GROUP_TITLES = {"en": {"start": "Start here", "foundations": "Proofs and foundations of mathematics",
                       "university": "University courses"},
                "de": {"start": "Hier anfangen", "foundations": "Beweise und Grundlagen der Mathematik",
                       "university": "Universitätskurse"}}


def t_catalog(games_json=None):
    dt = api(launch(clear=True))
    listed = [(f"{g['owner']}/{g['repo']}".lower(), g.get("group"))
              for g in dt.eval("fetch('/api/games').then(r => r.json())")]
    print("/api/games:", listed)
    if games_json:
        want = [(gid.lower(), c["group"]) for c in json.loads(Path(games_json).read_text())["catalog"]
                for gid in c["games"]]
        expect(listed == want, "/api/games: the games in the catalog's order, with their groups")
    starts = [i for i, (_, grp) in enumerate(listed) if i == 0 or grp != listed[i - 1][1]]
    groups = [listed[i][1] for i in starts]
    expect(None not in groups and len(groups) == len(set(groups)), f"every game in a group, a group's games together: {groups}")
    want_groups = [(grp, [gid for gid, g in listed if g == grp]) for grp in groups]
    for lang in ["en", "de"]:
        dt.eval(f"localStorage.setItem('i18nextLng','{lang}'); location.href='/'; true")
        time.sleep(7)
        dt = api(DevTools(S))
        page = dt.eval(CATALOG) or {"games": [], "groups": []}
        got = [(g["group"], g["games"]) for g in page["groups"]]
        expect(got == want_groups and page["games"] == [gid for gid, _ in listed],
               f"[{lang}] the groups in order, each with its games in order, every game in its group: {got}")
        for i, e in enumerate(page["groups"]):
            print(f"[{lang}] {e['group']}: {e['number']} {e['title']!r} / {e['text']!r} {e['background']}")
            expect(e["title"] == GROUP_TITLES[lang].get(e["group"]) and bool(e["text"]) and e["number"] == str(i + 1),
                   f"[{lang}] the heading of {e['group']}: its number, title and description")
            expect(e["background"] not in ("", "transparent", "rgba(0, 0, 0, 0)") and e["barBackground"] == e["background"]
                   and (i == 0 or e["background"] != page["groups"][i - 1]["background"]),
                   f"[{lang}] {e['group']}: a panel of its own colour, its title on it")
            dt.eval(f"document.querySelector('[data-group=\"{e['group']}\"]').scrollIntoView(); true")
            time.sleep(1)
            shot(f"40-catalog-{lang}-{e['group']}")
            pos = dt.eval(f"({MIDDLE})({json.dumps(e['group'])})")
            expect(e["position"] == "sticky" and abs(pos["title"] - pos["top"]) < 2,
                   f"[{lang}] {e['group']}: its title stays at the top while its games scroll by: {pos}")
            shot(f"41-catalog-{lang}-{e['group']}-middle")
    dt.eval("localStorage.setItem('i18nextLng','en'); true")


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

CLEAR_INPUT = r"""(() => { const ta = document.querySelector('textarea'); if (!ta) return false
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


def inventory_arrow(dt, name):
    """Clicks the inventory's arrow of `name` in an empty input; the input's text after it"""
    dt.eval(CLEAR_INPUT)
    r = dt.eval(CLICK_NTH + f"({json.dumps(f'Insert {chr(39)}{name}{chr(39)}')}, -1)")
    time.sleep(1.5)
    return r, (dt.eval("document.querySelector('textarea')?.value") or "").strip()


def t_inventory_insert():
    """The inventory's arrow inserts a theorem by the shortest name that the level resolves to it
    (content/short_names.lean, clear data). Logic OrIntro 5 (`open GameLogic`): `or_inl` for
    GameLogic.or_inl, and a proof written with it completes the level. Robo Babylon 5, which
    opens Finset and not Set: `subset_iff` for Finset.subset_iff, Set.subset_iff in full (both
    shown by their full names)."""
    dt = api(launch(clear=True))
    for gid, path, tabs, cases in [
            (LOGIC, f"/g/{LOGIC}/orintro/5", ["Open Inventory", "Theorems", "∨"],
             [("or_inl", "or_inl"), ("or_elim", "or_elim")]),
            (ROBO, f"/g/{ROBO}/babylon/5", ["Open Inventory", "Theorems", "Set"],
             [("Set.subset_iff", "Set.subset_iff"), ("Finset.subset_iff", "subset_iff")])]:
        st, iid = start(dt, gid)
        poll_phases(dt, iid)
        dt.eval(f"localStorage.setItem('i18nextLng','en'); location.href='{path}'; true")
        time.sleep(8)
        dt = api(DevTools(S))
        wait_ready(dt, path)
        for shown, want in cases:
            # on a phone an insertion goes back to the proof: the inventory is opened each time
            for label in tabs:
                print("click", label, dt.eval(CLICK_NTH + f"({json.dumps(label)}, -1)"))
                time.sleep(2)
            r, got = inventory_arrow(dt, shown)
            print(shown, r, repr(got))
            expect(got == want, f"{gid}: the arrow of {shown} inserts {want!r}")
            shot(f"80-insert-{gid.split('/')[1]}-{want}")
        if gid == LOGIC:
            typed(dt, "exact or_elim h2 (λc ↦ or_inl (h1 c)) or_inr")
            time.sleep(8)
            expect("Level completed" in (dt.eval("document.body.innerText") or ""),
                   "Logic OrIntro 5: a proof with the inserted or_inl completes the level")
        dt = api(DevTools(S))


def t_inventory_docs():
    """Knights and Knaves 2, level 3 (clear data; en, ru): the text tells the player to rewrite with
    iff_iff_and_or_not_and_not, so the inventory offers it with its doc, in the player's language
    (content/patches/KnightsAndKnaves-Lean4Game/inventory.patch); written without `.symm`, which
    the game server checks, it completes the level."""
    dt = api(launch(clear=True))
    st, iid = start(dt, KNK)
    poll_phases(dt, iid)
    name = "iff_iff_and_or_not_and_not"
    for lang, tabs, doc in [("en", ["Open Inventory", "Theorems", "Logic"], "both are true or both are false"),
                            ("ru", ["Открыть: Инвентарь", "Теоремы"], "когда оба истинны или оба ложны")]:
        path = f"/g/{KNK}/knightsandknaves2/3"
        dt.eval(f"localStorage.setItem('i18nextLng','{lang}'); location.href='{path}'; true")
        time.sleep(8)
        dt = api(DevTools(S))
        wait_ready(dt, path)
        for label in tabs:
            print("click", label, dt.eval(CLICK_NTH + f"({json.dumps(label)}, -1)"))
            time.sleep(2)
        print("click", name, dt.eval(CLICK_NTH + f"({json.dumps(name)}, -1)"))
        time.sleep(3)
        shot(f"82-knk-inventory-{lang}")
        text = dt.eval("document.body.innerText") or ""
        expect(doc in text, f"KnK 2/3 ({lang}): the inventory has {name} with its doc")
    dt, text = solve(dt, f"/g/{KNK}/knightsandknaves2/3",
                     ["rw [← iff_iff_and_or_not_and_not] at stR", "exact ⟨stR.mpr stI, stI.mpr (stR.mpr stI)⟩"])
    shot("82-knk-solved")
    expect("Level completed" in text, "KnK 2/3: a proof with iff_iff_and_or_not_and_not completes the level")


def solve(dt, path, steps, lang="en"):
    dt.eval(f"localStorage.setItem('i18nextLng','{lang}'); location.href='{path}'; true")
    time.sleep(8)
    dt = api(DevTools(S))
    wait_ready(dt, path)
    for step in steps:
        typed(dt, step)
        time.sleep(6)
    return dt, dt.eval("document.body.innerText") or ""


def t_truth_tables():
    """Knights and Knaves Logic 8, solved (clear data; en, ru): its truth table is display math
    with five columns of five rows, no KaTeX error (content/patches/KnightsAndKnaves-Lean4Game);
    its horizontal lines are drawn (client/zz-single-katex.patch); wider than a phone's screen,
    it scrolls sideways (client/wide-math.patch)."""
    dt = api(launch(clear=True))
    st, iid = start(dt, KNK)
    poll_phases(dt, iid)
    table = r"""(() => { const d = [...document.querySelectorAll('.katex-display')].at(-1)
      if (!d) return null
      // KaTeX ends each column with an empty strut
      const cells = [...d.querySelectorAll('.col-align-c')]
        .map(c => [...c.querySelectorAll('.vlist > span')].filter(s => s.textContent.trim()).length)
      // the horizontal lines, drawn by KaTeX's stylesheet
      const lines = [...d.querySelectorAll('.katex-hline, .hline')].filter(h => {
        const c = getComputedStyle(h)
        return c.borderBottomStyle === 'solid' && parseFloat(c.borderBottomWidth) > 0 })
      d.scrollLeft = 1000
      return {errors: document.querySelectorAll('.katex-error').length, columns: cells.length, rows: cells,
              lines: lines.length, wide: d.scrollWidth > d.clientWidth, scrolled: d.scrollLeft > 0} })()"""
    for lang in ("en", "ru"):
        dt, text = solve(dt, f"/g/{KNK}/logic/8", ["exact PsameQ.mp hP"], lang)
        time.sleep(3)
        t = dt.eval(table)
        print(lang, t)
        shot(f"81-knk-table-{lang}")
        expect(t is not None and t["errors"] == 0 and t["columns"] == 5 and all(r == 5 for r in t["rows"]),
               f"KnK Logic 8 ({lang}): the truth table has 5 columns of 5 rows, no error")
        expect(t is not None and t["lines"] == 6, f"KnK Logic 8 ({lang}): its six horizontal lines are drawn")
        expect(t is not None and (not t["wide"] or t["scrolled"]),
               f"KnK Logic 8 ({lang}): a table wider than the screen scrolls sideways")
        shot(f"81-knk-table-{lang}-scrolled")


def t_logic_solutions():
    """Logic IffIntro 5 (clear data): the long solution of its conclusion, typed as one step,
    completes the level, and the conclusion shows it and the short one, both with the level's
    h1, h2 (content/patches/lean4game-logic)."""
    dt = api(launch(clear=True))
    st, iid = start(dt, LOGIC)
    poll_phases(dt, iid)
    dt, text = solve(dt, f"/g/{LOGIC}/iffintro/5", [LOGIC_IFF5_LONG])
    blocks = [b.strip() for b in dt.eval("[...document.querySelectorAll('pre')].map(p => p.innerText)") or []]
    print(len(blocks), [b[:40] for b in blocks])
    shot("82-logic-pasted")
    expect("Level completed" in text, "Logic IffIntro 5: the conclusion's long solution, pasted, completes it")
    expect(LOGIC_IFF5_LONG.strip() in blocks and "rw [← h1] at h2\nexact h2" in blocks
           and not any("h₁" in b or "h₂" in b for b in blocks),
           "Logic IffIntro 5: the conclusion shows that solution, and the other one with h1, h2")


def t_logic_translations():
    """The Logic game in Russian (clear data): OrIntro 5 is a poem, IffIntro 5 and 6 play
    Mafia; in Ukrainian too; no Resistance or spies left."""
    dt = api(launch(clear=True))
    st, iid = start(dt, LOGIC)
    poll_phases(dt, iid)
    for lang, path, want in [("ru", "orintro/5", ["Все ликуют там и тут", "Так иль этак — повезёт!"]),
                             ("ru", "iffintro/5", ["Мафию", "Кто мирный, а кто мафиози?", "Петя — за мафию"]),
                             ("ru", "iffintro/6", ["«Мафию»", "играют за мирных"]),
                             ("uk", "iffintro/5", ["Мафію", "Хто мирний, а хто мафіозі?"])]:
        dt, text = page_text(dt, f"/g/{LOGIC}/{path}", lang)
        shot(f"84-logic-{lang}-{path.replace('/', '-')}")
        bad = [w for w in ("Сопротивлен", "шпион", "Опір", "Опор", "шпигун") if w in text]
        expect(all(w in text for w in want) and not bad, f"Logic {path} ({lang}): {want}, none of {bad}")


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
    cleared): progress in GID, e.g. for progress tests."""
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
    # until Robo's install has finished and the page has started its game (xz: several seconds)
    t0 = time.time()
    while True:
        log = adb(S, "logcat", "-d", "-s", "LeanContent:*")
        last = log.rsplit(f"bundles for {ROBO}", 1)
        n = re.findall(r"installing (\d+) $", last[0])
        if len(last) == 2 and n and last[1].count(" installed ") >= int(n[-1]):
            break
        if time.time() - t0 > 300:
            sys.exit("Robo's install did not finish")
        time.sleep(1)
    time.sleep(5)
    dt = api(DevTools(S))
    st, iid = start(dt, ROBO)
    phases, j = poll_phases(dt, iid)
    print("phases after freeing space:", phases)
    r = dt.eval(f"__t.check('{iid}', '{ROBO}', 'Logo', 1, {json.dumps(robo_reference(*ROBO_L1))})")
    expect(r["completed"], "Robo works after freeing space")


# ---- loading levels, recovering Lean (v0.4.2) ----

GO = r"""((path) => { history.pushState({}, '', path); dispatchEvent(new PopStateEvent('popstate', {state: {}}));
  return location.pathname })"""
# what the level page shows: ready = input enabled; errors as the client words them
PAGE = r"""(() => {
  const ta = document.querySelector('textarea')
  const txt = document.body.innerText
  const pre = [...document.querySelectorAll('pre')].map(p => p.innerText)
  return {path: location.pathname, ready: !!ta && !ta.disabled, disabled: ta ? ta.disabled : null,
          placeholder: ta ? ta.placeholder : null, value: ta ? ta.value : null,
          checkError: /could not be checked/.test(txt), startError: /could not be started/.test(txt),
          completed: /Level completed/.test(txt), tabs: (txt.match(/Active Goal/g) || []).length,
          statement: pre.filter(t => /^(theorem|def|example) /.test(t)).length,
          buttons: [...document.querySelectorAll('button')].map(b => b.innerText.trim()).filter(t => t),
          text: txt} })()"""
ROBO_W = f"/g/{ROBO}"


def page(dt):
    return dt.eval(PAGE)


def go(dt, path):
    print("go", dt.eval(GO + f"({json.dumps(path)})"), flush=True)


def wait_ready(dt, path, timeout=120, errors=None):
    """Seconds until the level at `path` shows its result with the input enabled (or its level
    is completed); None on timeout. `errors` collects the error texts seen meanwhile."""
    t0 = time.time()
    time.sleep(0.3)
    while time.time() - t0 < timeout:
        p = page(dt)
        if errors is not None and (p["checkError"] or p["startError"]):
            errors.append(p["text"][-300:])
        if p["path"] == path and (p["ready"] or p["completed"]) and not p["statement"]:
            return round(time.time() - t0, 1)
        time.sleep(0.2)
    print("not ready:", {k: v for k, v in page(dt).items() if k != "text"})
    return None


def lean_tree():
    """The Lean processes: [(pid, ppid, 'server' | 'worker')]"""
    out = []
    for line in sh("ps -A -o PID,PPID,ARGS | grep liblean.so | grep -v grep").splitlines():
        cols = line.split()
        if len(cols) >= 3:
            out.append((cols[0], cols[1], "worker" if "--worker" in line else "server"))
    return out


def server_log():
    return adb(S, "logcat", "-d", "-s", "LeanServer:*", check=False)


def open_level(dt, path, lang="en"):
    """Loads the page `path` (the client starts its own Lean instance)"""
    dt.eval(f"localStorage.setItem('i18nextLng','{lang}'); location.href='{path}'; true")
    time.sleep(3)
    return DevTools(S)


def typed(dt, text):
    print("typed:", text, dt.eval(TYPE_AND_EXECUTE + f"({json.dumps(text)})"), flush=True)


def t_lost_instance():
    """Lean gone (NNG Tutorial 2, clear data): the Lean server process is killed, as Android may do,
    and a command is executed: the app starts Lean again by itself, the command gets its result
    and no error is shown at any time. The same after the instance was stopped, as after ten idle
    minutes."""
    dt = api(launch(clear=True))
    st, iid = start(dt, NNG)
    poll_phases(dt, iid)
    path = f"/g/{NNG}/tutorial/2"
    dt = open_level(dt, path)
    expect(wait_ready(dt, path) is not None, "Tutorial 2 loads")
    ref = reference(NNG, "Tutorial", 2)
    servers = [p for p, _, k in lean_tree() if k == "server"]
    print("servers:", servers)
    sh(f"kill -9 {servers[0]}")
    time.sleep(1)
    errors = []
    typed(dt, ref[0])
    t = wait_ready(dt, path, errors=errors)
    p = page(dt)
    print("after the kill:", t, "s", {k: v for k, v in p.items() if k != "text"})
    expect(t is not None and ref[0] in p["text"] and p["value"] == "", "the command's result arrives after Lean was killed")
    expect(not errors, f"no error shown meanwhile {errors[:1]}")
    new = [p for p, _, k in lean_tree() if k == "server"]
    expect(bool(new) and new[0] != servers[0], "a new Lean server runs")

    # as after ten idle minutes: the app stops the instance
    dt.eval("""(() => { const f = window.fetch; window.__ids = new Set()
      window.fetch = function (input, init) { const u = typeof input === 'string' ? input : input.url
        const m = /instances\\/([^/]+)\\/check/.exec(u); if (m) window.__ids.add(m[1]); return f.apply(this, arguments) }
      return true })()""")
    typed(dt, "simp")  # fails in this level; it only makes the client name its instance
    wait_ready(dt, path)
    ids = dt.eval("[...window.__ids]")
    print("instance:", ids)
    dt.eval(f"fetch('/api/lean/instances/{ids[-1]}/stop', {{method: 'POST'}}).then(r => r.status)")
    time.sleep(2)
    errors = []
    dt.eval(CLEAR_INPUT)
    typed(dt, ref[-1])
    t = wait_ready(dt, path, errors=errors)
    p = page(dt)
    expect(t is not None and p["completed"] and not p["checkError"],
           f"after the instance was stopped, the last command completes the level ({t}s)")
    expect(not errors, f"no error shown meanwhile {errors[:1]}")
    shot("60-lost-instance")


def t_crash_loop():
    """Lean killed again and again (NNG Tutorial 2, clear data; test hook slowCheck): the third
    time while a check waits on Lean and another waits behind it. After the third unexpected end
    within ten minutes the app does not start Lean by itself any more: both checks answer 503,
    the page says why and offers to start Lean again, no Lean process runs, also not after the
    keepalive, and the client does not keep asking; the button starts Lean again."""
    dt = api(launch(clear=True, hooks={"slowCheck": "slowmarker", "checkTimeoutMs": "90000"}))
    st, iid = start(dt, NNG)
    poll_phases(dt, iid)
    path = f"/g/{NNG}/tutorial/2"
    dt = open_level(dt, path)
    expect(wait_ready(dt, path) is not None, "Tutorial 2 loads")
    dt.eval("""(() => { const f = window.fetch; window.__ids = []; window.__count = 0
      window.fetch = function (input, init) { const u = typeof input === 'string' ? input : input.url
        if (/\\/api\\/lean/.test(u)) window.__count++
        const m = /instances\\/([^/]+)\\/check/.exec(u); if (m) window.__ids.push(m[1])
        return f.apply(this, arguments) }; return true })()""")
    for i, cmd in enumerate(["rfl", "simp"]):
        servers = [p for p, _, k in lean_tree() if k == "server"]
        print(f"kill {i + 1}:", servers)
        sh(f"kill -9 {servers[0]}")
        time.sleep(1)
        dt.eval(CLEAR_INPUT)
        typed(dt, cmd)
        expect(wait_ready(dt, path, timeout=60) is not None, f"after kill {i + 1}, Lean is started again")
    # the third time: a check waits on Lean, another one waits behind it
    dt.eval(CLEAR_INPUT)
    typed(dt, "skip -- slowmarker")
    time.sleep(2)
    iid = dt.eval("window.__ids.at(-1)")
    dt.eval(f"""(() => {{ window.__queued = null
      fetch('/api/lean/instances/{iid}/check', {{method: 'POST', headers: {{'Content-Type': 'application/json'}},
        body: JSON.stringify({{world: 'Tutorial', level: 2, difficulty: 2, inventory: [], tactics: ['rfl']}})}})
        .then(r => {{ window.__queued = r.status }}); return true }})()""")
    time.sleep(1)
    servers = [p for p, _, k in lean_tree() if k == "server"]
    print("kill 3:", servers)
    sh(f"kill -9 {servers[0]}")
    time.sleep(4)
    queued = dt.eval("window.__queued")
    print("the queued check answered", queued)
    expect(queued == 503, f"the check waiting behind answers 503 ({queued})")
    dt.eval("window.__count = 0")
    time.sleep(5)
    p = page(dt)
    shot("61-crash-loop")
    print({k: v for k, v in p.items() if k != "text"}, p["text"][-400:])
    expect("several times" in p["text"], "the page says Lean was stopped repeatedly")
    expect("Start Lean again" in p["buttons"], "with a button to start Lean again")
    time.sleep(70)  # past a keepalive
    expect(not lean_tree(), f"no Lean process runs by itself {lean_tree()}")
    n = dt.eval("window.__count")
    # a keepalive, and the client's retries of the start; a loop asked about 40 times a second
    expect(n <= 20, f"the client does not keep asking ({n} requests in 75 s)")
    p = page(dt)
    expect("several times" in p["text"] and "Start Lean again" in p["buttons"], "still says why, after the keepalive")
    print("click", dt.eval(CLICK_NTH + "('Start Lean again', -1)"))
    time.sleep(10)
    # (the proof still ends with the command that waits on Lean, so the level does not load)
    p = page(dt)
    shot("62-crash-loop-restarted")
    expect(any(k == "server" for _, _, k in lean_tree()) and "several times" not in p["text"]
           and not p["startError"], f"the button starts Lean ({lean_tree()})")


def t_worker_crash():
    """A Lean worker killed while it loads a level (Robo Babylon 4, clear data): the app checks
    again on a fresh worker; the result arrives without an error."""
    dt = api(launch(clear=True))
    st, iid = start(dt, ROBO)
    poll_phases(dt, iid)
    path = f"{ROBO_W}/babylon/4"
    dt = open_level(dt, path)
    killed = None
    t0 = time.time()
    while time.time() - t0 < 30 and not killed:
        workers = [p for p, _, k in lean_tree() if k == "worker"]
        if workers:
            # at once: a worker loads Babylon 4's imports in less than a second
            sh(f"kill -9 {workers[0]}")
            killed = workers[0]
        time.sleep(0.2)
    print("killed worker", killed)
    errors = []
    t = wait_ready(dt, path, errors=errors)
    p = page(dt)
    log = server_log()
    print("\n".join(l for l in log.splitlines() if "checking again" in l or "check failed" in l)[-800:])
    expect(killed is not None, "a worker was killed while loading")
    expect(t is not None and p["tabs"] >= 1 and not errors, f"the level loads without an error ({t}s, {errors[:1]})")
    expect("checking again" in log, "the app checked again on a fresh worker")


def timed_command(dt, path, cmd):
    """Seconds from executing `cmd` in the level at `path` to its result (it may fail): a check
    the client has not cached, unlike the result shown when going back to a level"""
    dt.eval(CLEAR_INPUT)
    t0 = time.time()
    typed(dt, cmd)
    t = wait_ready(dt, path)
    return None if t is None else round(time.time() - t0, 1)


def t_level_switch():
    """Back and forth between levels (Robo, clear data), executing a new command on each visit.
    Babylon 4, 5 and 6 import the same modules: after the first level, each command's result
    comes in a few seconds, with one document (the next level may be loaded ahead of time).
    Cantor 1 and 2 import different modules (2 imports 1): both work, with at most two Lean
    workers."""
    dt = api(launch(clear=True))
    st, iid = start(dt, ROBO)
    poll_phases(dt, iid)
    dt = open_level(dt, f"{ROBO_W}/babylon/4")
    times = {"babylon/4 load": wait_ready(dt, f"{ROBO_W}/babylon/4")}
    for i, lv in enumerate(["babylon/5", "babylon/6", "babylon/5", "babylon/4", "babylon/6"]):
        path = f"{ROBO_W}/{lv}"
        go(dt, path)
        wait_ready(dt, path)
        t = timed_command(dt, path, f"have h{i} : 1 = 1 := rfl")
        times[f"{lv} #{i}"] = t
        workers = [p for p, _, k in lean_tree() if k == "worker"]
        expect(t is not None and t < 3.0, f"{lv}: same imports, a command's result in {t}s")
        expect(len(workers) <= 2, f"{lv}: at most two workers ({workers})")
    for i, lv in enumerate(["cantor/1", "cantor/2", "cantor/1", "cantor/2"]):
        path = f"{ROBO_W}/{lv}"
        go(dt, path)
        wait_ready(dt, path)
        t = timed_command(dt, path, f"have c{i} : 1 = 1 := rfl")
        times[f"{lv} #{i}"] = t
        workers = [p for p, _, k in lean_tree() if k == "worker"]
        p = page(dt)
        expect(t is not None and not p["checkError"] and p["tabs"] >= 1, f"{lv}: works ({t}s)")
        expect(len(workers) <= 2, f"{lv}: at most two workers ({workers})")
    print("times:", times)
    shot("63-level-switch")


def t_prepare():
    """Loading ahead of time (Robo, clear data). On Babylon's introduction Lean starts and opens the
    document of level 1 (the app's log says so); level 1 then opens in a few seconds. On Cantor 1,
    once its result is there, level 2 (other imports) is opened ahead of time, and is then quick."""
    dt = api(launch(clear=True))
    st, iid = start(dt, ROBO)
    poll_phases(dt, iid)
    dt = open_level(dt, f"{ROBO_W}/babylon")
    time.sleep(20)  # reading the introduction
    ahead = [l for l in server_log().splitlines() if "ahead of time" in l]
    print("\n".join(ahead))
    expect(len(ahead) == 1, "the world's first level is opened ahead of time")
    go(dt, f"{ROBO_W}/babylon/1")
    t = wait_ready(dt, f"{ROBO_W}/babylon/1")
    expect(t is not None and t < 3.0, f"Babylon 1 is ready in {t}s")
    go(dt, f"{ROBO_W}/cantor/1")
    t1 = wait_ready(dt, f"{ROBO_W}/cantor/1")
    print("Cantor 1:", t1)
    time.sleep(20)  # solving level 1
    ahead = [l for l in server_log().splitlines() if "ahead of time" in l]
    print("\n".join(ahead))
    expect(len(ahead) == 2, "Cantor 2 (other imports) is opened ahead of time")
    go(dt, f"{ROBO_W}/cantor/2")
    t = wait_ready(dt, f"{ROBO_W}/cantor/2")
    expect(t is not None and t < 3.0, f"Cantor 2 is ready in {t}s")
    shot("64-prepared")


def t_timeout():
    """A check that takes too long (test hooks: a check whose proof contains `slowmarker` waits
    past a 15 s timeout), Robo Babylon 4, clear data: it answers that it timed out, with a button
    to check again; the instance's Lean processes, server and workers, are gone; then Babylon 5
    loads on a new instance, and Babylon 6 is quick again."""
    dt = api(launch(clear=True, hooks={"slowCheck": "slowmarker", "checkTimeoutMs": "15000"}))
    st, iid = start(dt, ROBO)
    poll_phases(dt, iid)
    path = f"{ROBO_W}/babylon/4"
    dt = open_level(dt, path)
    expect(wait_ready(dt, path) is not None, "Babylon 4 loads")
    before = lean_tree()
    typed(dt, "skip -- slowmarker")
    t0 = time.time()
    while time.time() - t0 < 60 and "timed out" not in page(dt)["text"]:
        time.sleep(1)
    p = page(dt)
    shot("65-timeout")
    expect("timed out" in p["text"] and "Check again" in p["buttons"], "the check timed out, with a button to check again")
    time.sleep(5)
    pids = {p for p, _, _ in lean_tree()}
    expect(not pids & {p for p, _, _ in before}, f"the instance's Lean processes are gone ({before} -> {lean_tree()})")
    go(dt, f"{ROBO_W}/babylon/5")
    t = wait_ready(dt, f"{ROBO_W}/babylon/5")
    expect(t is not None, f"Babylon 5 loads on a new instance ({t}s)")
    go(dt, f"{ROBO_W}/babylon/6")
    t = wait_ready(dt, f"{ROBO_W}/babylon/6")
    expect(t is not None and t < 3.0, f"Babylon 6 is quick ({t}s)")


def t_single_doc():
    """One document at a time (test hook maxDocs 1, as when memory is low), Robo, clear data,
    executing a new command on each visit: Cantor 1 and 2 (other imports) back and forth work,
    with one worker; nothing is opened ahead of time; Babylon 4 to 5 (same imports) stays quick."""
    dt = api(launch(clear=True, hooks={"maxDocs": "1"}))
    st, iid = start(dt, ROBO)
    poll_phases(dt, iid)
    dt = open_level(dt, f"{ROBO_W}/cantor/1")
    expect(wait_ready(dt, f"{ROBO_W}/cantor/1") is not None, "Cantor 1 loads")
    for i, lv in enumerate(["cantor/2", "cantor/1", "cantor/2", "babylon/4", "babylon/5"]):
        path = f"{ROBO_W}/{lv}"
        go(dt, path)
        wait_ready(dt, path)
        t = timed_command(dt, path, f"have s{i} : 1 = 1 := rfl")
        time.sleep(1)
        workers = [p for p, _, k in lean_tree() if k == "worker"]
        expect(t is not None and not page(dt)["checkError"], f"{lv} works ({t}s)")
        expect(len(workers) <= 1, f"{lv}: one worker ({workers})")
        if lv == "babylon/5":
            expect(t < 3.0, f"same imports still quick ({t}s)")
    expect("ahead of time" not in server_log(), "nothing opened ahead of time")


def trim_memory(level):
    out = adb(S, "shell", "am", "send-trim-memory", PKG, level, check=False)
    print("send-trim-memory", level, out.strip())
    time.sleep(2)


def t_trim():
    """Android reports low memory (am send-trim-memory), Robo, clear data. RUNNING_LOW closes the
    document opened ahead of time (Cantor 2), and a command on Cantor 1 still gets its result
    quickly in its open document. RUNNING_CRITICAL right after a command on Babylon 4 (the same
    imports as Cantor 1) closes the other document (Cantor 2's) but not the one the check uses:
    the result arrives without an error, with one Lean worker left."""
    dt = api(launch(clear=True))
    st, iid = start(dt, ROBO)
    poll_phases(dt, iid)
    c1 = f"{ROBO_W}/cantor/1"
    dt = open_level(dt, c1)
    expect(wait_ready(dt, c1) is not None, "Cantor 1 loads")
    time.sleep(15)  # Cantor 2 is loaded ahead of time
    workers = [p for p, _, k in lean_tree() if k == "worker"]
    expect(len(workers) == 2 and "ahead of time" in server_log(), f"Cantor 2 opened ahead of time ({workers})")
    trim_memory("RUNNING_LOW")
    workers = [p for p, _, k in lean_tree() if k == "worker"]
    expect(len(workers) == 1, f"RUNNING_LOW: the document opened ahead of time is closed ({workers})")
    t = timed_command(dt, c1, "have t0 : 1 = 1 := rfl")
    expect(t is not None and t < 3.0 and not page(dt)["checkError"], f"Cantor 1 still quick in its document ({t}s)")
    c2 = f"{ROBO_W}/cantor/2"
    go(dt, c2)
    expect(wait_ready(dt, c2) is not None, "Cantor 2 loads")
    b4 = f"{ROBO_W}/babylon/4"
    go(dt, b4)
    expect(wait_ready(dt, b4) is not None, "Babylon 4 loads")
    dt.eval(CLEAR_INPUT)
    t0 = time.time()
    typed(dt, "have t1 : 1 = 1 := rfl")
    trim_memory("RUNNING_CRITICAL")
    t = wait_ready(dt, b4)
    p = page(dt)
    time.sleep(1)
    workers = [p for p, _, k in lean_tree() if k == "worker"]
    print("after RUNNING_CRITICAL:", round(time.time() - t0, 1), "s", workers)
    expect(t is not None and not p["checkError"] and "have t1" in p["text"], "the check during the trim gets its result")
    expect(len(workers) == 1, f"RUNNING_CRITICAL: one worker left ({workers})")
    t = timed_command(dt, b4, "have t2 : 1 = 1 := rfl")
    expect(t is not None and t < 3.0, f"Babylon 4's document was kept ({t}s)")


def t_loading_view():
    """While Lean loads a level (Robo Samarkand 1, clear data, the page opened right away): the
    level's introduction and its statement as Lean code are shown, and the input is disabled and
    says what Lean is doing; once loaded, the goal replaces the statement."""
    dt = api(launch(clear=True))
    st, iid = start(dt, ROBO)
    poll_phases(dt, iid)
    intro = json.loads(sh(f"cat {LIB}/games/{ROBO}/.i18n/en/Game.json")).get("Intro Samarkand L01", "")
    print("intro:", intro[:80])
    dt.eval(f"localStorage.setItem('i18nextLng','en'); location.href='{ROBO_W}/samarkand/1'; true")
    time.sleep(0.5)
    dt = DevTools(S)
    seen = []
    t0 = time.time()
    while time.time() - t0 < 30:
        try:
            p = page(dt)
        except Exception:  # noqa: BLE001 - the page is still loading
            time.sleep(0.2)
            continue
        if p["ready"]:
            break
        if p["statement"]:
            seen.append(p)
            if len(seen) == 1:
                shot("66-loading-view")
        time.sleep(0.2)
    print(len(seen), "samples while loading;", {k: v for k, v in (seen[-1] if seen else {}).items() if k != "text"})
    phases = {"Starting Lean…", "Loading the libraries of the game…", "Checking the proof…"}
    expect(bool(seen) and all(s["disabled"] for s in seen), "while loading: the statement is shown, the input disabled")
    expect(any(s["placeholder"] in phases for s in seen), "the input says what Lean is doing")
    plain = re.sub(r"[*_`]", "", intro)[:40]  # as rendered from Markdown
    expect(any(plain in s["text"] for s in seen), "the introduction is shown while loading")
    t = wait_ready(dt, f"{ROBO_W}/samarkand/1")
    p = page(dt)
    expect(t is not None and p["statement"] == 0 and p["tabs"] >= 1, "loaded: the goal replaces the statement")
    expect(p["placeholder"] == "Enter a tactic", "the input asks for a tactic again")


def t_fence():
    """Robo's documentation of `funext` (game page, inventory, clear data): its code blocks end
    where they should (Robo writes "```." at the end of a sentence): no ``` is shown and the text
    after the blocks is not code."""
    dt = api(launch(clear=True))
    st, iid = start(dt, ROBO)
    poll_phases(dt, iid)
    dt = open_level(dt, f"{ROBO_W}/vieta/5")
    wait_ready(dt, f"{ROBO_W}/vieta/5")
    for label in ["Open Inventory", "Tactics", "funext"]:
        print("click", label, dt.eval(CLICK_NTH + f"({json.dumps(label)}, -1)"))
        time.sleep(2)
    shot("67-funext-doc")
    doc = dt.eval(r"""(() => { const h = [...document.querySelectorAll('h1, h2, h3')].find(e => e.innerText.trim() === 'funext')
      const box = h ? h.parentElement : document.body
      return {text: box.innerText, pre: [...box.querySelectorAll('pre')].map(p => p.innerText)} })()""")
    print(doc)
    expect("f x = g x" in "".join(doc["pre"]), "the code block with f x = g x is shown")
    expect("```" not in doc["text"], "no ``` is shown")
    expect(not any("Further details" in p or "Introduced in" in p for p in doc["pre"]), "the text after it is not code")


DOCS = "https://appassets.androidplatform.net/mathlib4_docs"


def docs_tools(timeout=30):
    """The offline documentation's WebView (DocsActivity)"""
    t0 = time.time()
    while True:
        try:
            return DevTools(S, port=9223, want=lambda u: "/mathlib4_docs" in u)
        except StopIteration:
            if time.time() - t0 > timeout:
                raise
            time.sleep(0.5)


DOC_PAGE = r"""(async (anchor) => {
  for (let i = 0; i < 100 && document.readyState !== 'complete'; i++) await new Promise(r => setTimeout(r, 100))
  const e = anchor ? document.getElementById(anchor) : null
  const r = e ? e.getBoundingClientRect() : null
  const external = performance.getEntriesByType('resource').map(x => x.name).filter(n => !n.startsWith(location.origin))
  return {href: location.href, title: document.title, found: !!e, top: r && r.top, height: innerHeight,
          text: e ? e.innerText.slice(0, 300) : document.body.innerText.slice(0, 300), external,
          h1: [...document.querySelectorAll('h1')].map(h => h.innerText.trim()).find(t => t), what: (document.getElementById('what') || {}).textContent,
          online: (document.getElementById('online') || {}).href} })"""


def doc_goto(ddt, url, anchor, wait=20):
    """Load URL in the documentation's WebView; its state once ANCHOR (or the page) is there"""
    ddt.eval(f"location.href = {json.dumps(url)}; true")
    t0 = time.time()
    while True:
        time.sleep(1)
        try:
            d = ddt.eval(DOC_PAGE + f"({json.dumps(anchor)})")
        except Exception as e:  # noqa: BLE001 - the page is changing
            d = {"error": str(e)[:100]}
        if d.get("found") or time.time() - t0 > wait:
            return d


def blocked():
    return [l for l in adb(S, "logcat", "-d", check=False).splitlines() if "blocked request" in l]


def t_docs():
    """Robo Vieta 5 (clear data): the inventory's "Mathlib documentation" of a tactic opens the
    offline documentation at the tactic; a theorem's link (find) lands at the theorem, also as a
    fragment-only find; MathJax renders a docstring's math; the search page finds a theorem; the
    directory index works; a name the documentation leaves out and a page that is not included get
    the app's page with the online link; nothing is requested from outside the app; back returns
    to the level without reloading it, with the same Lean."""
    dt = api(launch(clear=True))
    st, iid = start(dt, ROBO)
    poll_phases(dt, iid)
    path = f"{ROBO_W}/vieta/5"
    dt = open_level(dt, path)
    expect(wait_ready(dt, path) is not None, "Vieta 5 loads")
    dt.eval("window.__marker = 42; true")
    servers = [p for p, _, k in lean_tree() if k == "server"]
    for label in ["Open Inventory", "Tactics", "funext"]:
        print("click", label, dt.eval(CLICK_NTH + f"({json.dumps(label)}, -1)"))
        time.sleep(2)
    link = dt.eval(r"""(() => { const a = [...document.querySelectorAll('a')].find(a => /mathlib4_docs/.test(a.href))
      if (!a) return null; a.dispatchEvent(new MouseEvent('click', {bubbles: true, cancelable: true, button: 0})); return a.href })()""")
    print("link:", link)
    expect(link == "https://leanprover-community.github.io/mathlib4_docs/tactics.html#userName-funext",
           f"funext's documentation links to the tactic ({link})")
    ddt = docs_tools()
    t0 = time.time()
    # until the target is in view: the app scrolls to it again once the page is complete (the
    # long page reflows while it loads)
    while time.time() - t0 < 20:
        d = ddt.eval(DOC_PAGE + "('userName-funext')")
        if d["found"] and d["top"] is not None and 0 <= d["top"] < d["height"]:
            break
        time.sleep(1)
    shot("70-docs-tactic")
    print("tactic:", {k: v for k, v in d.items() if k != "text"}, f"after {time.time() - t0:.1f}s")
    expect(d["href"] == f"{DOCS}/tactics.html#userName-funext" and d["found"] and 0 <= d["top"] < d["height"],
           "the documentation opens in the app at the tactic, in view")
    expect("funext" in d["text"], "with the tactic's documentation")

    d = doc_goto(ddt, f"{DOCS}/find/?pattern=Finset.sum_insert#doc", "Finset.sum_insert")
    print("find:", {k: v for k, v in d.items() if k != "text"})
    expect(d["found"] and d["href"].startswith(f"{DOCS}/Mathlib/") and d["href"].endswith("#Finset.sum_insert"),
           "a theorem's link (find) lands at the theorem")
    d = doc_goto(ddt, f"{DOCS}/find/#doc/Fin", "Fin")
    expect(d["found"] and d["href"] == f"{DOCS}/Init/Prelude.html#Fin", f"a fragment-only find, and Fin is there ({d['href']})")

    d = doc_goto(ddt, f"{DOCS}/find/?pattern=Finset.Icc#doc", "Finset.Icc")
    t0 = time.time()
    while time.time() - t0 < 20:
        mj = ddt.eval(r"""(() => ({version: window.MathJax && MathJax.version,
          math: document.querySelectorAll('mjx-container').length,
          raw: [...document.querySelectorAll('.decl')].some(e => /\$[^$]+\$/.test(e.innerText))}))()""")
        if mj["math"]:
            break
        time.sleep(1)
    shot("71-docs-math")
    print("MathJax:", mj)
    expect(mj.get("version") == "3.2.2" and mj["math"] > 0, "MathJax (the app's copy) renders the docstrings' math")

    d = doc_goto(ddt, f"{DOCS}/search.html?q=sum_insert", None, wait=3)
    t0 = time.time()
    while time.time() - t0 < 20:
        res = ddt.eval(r"""(() => { const sr = document.querySelector('#search_results')
          return {state: sr && sr.getAttribute('state'), links: sr ? [...sr.querySelectorAll('a')].map(a => a.href).slice(0, 5) : []} })()""")
        if res["state"] == "done" and res["links"]:
            break
        time.sleep(1)
    print("search:", res)
    expect(any(l.endswith("#Finset.sum_insert") and l.startswith(DOCS) for l in res["links"]), "the search page finds the theorem")

    d = doc_goto(ddt, f"{DOCS}/", None, wait=3)
    expect("documentation" in (d["h1"] or "").lower(), f"the documentation's index ({d['h1']})")

    d = doc_goto(ddt, f"{DOCS}/find/?pattern=Bool.noConfusion#doc", None, wait=6)
    shot("72-docs-excluded")
    print("excluded:", {k: v for k, v in d.items() if k != "text"})
    expect(d["h1"] == "Not in the offline documentation" and d["what"] == "Bool.noConfusion"
           and d["online"] == "https://leanprover-community.github.io/mathlib4_docs/find/?pattern=Bool.noConfusion#doc",
           "a name the documentation leaves out: the app's page, with the online link")
    d = doc_goto(ddt, f"{DOCS}/Mathlib/Order/Basic.html#le_refl", None, wait=4)
    print("not included:", {k: v for k, v in d.items() if k != "text"})
    expect(d["h1"] == "Not in the offline documentation"
           and d["online"] == "https://leanprover-community.github.io/mathlib4_docs/Mathlib/Order/Basic.html#le_refl",
           "a page that is not included: the app's page, with the online link")
    out = blocked()
    expect(not out, f"nothing requested from outside the app {out[:2]}")

    for _ in range(12):
        adb(S, "shell", "input", "keyevent", "4")
        time.sleep(0.7)
        if "DocsActivity" not in adb(S, "shell", "dumpsys", "activity", "activities", check=False).split("mResumedActivity")[-1][:300]:
            break
    time.sleep(1)
    dt = DevTools(S)
    p = page(dt)
    marker = dt.eval("window.__marker")
    expect(p["path"] == path and marker == 42, f"back at the level, not reloaded ({p['path']}, {marker})")
    expect([p for p, _, k in lean_tree() if k == "server"] == servers, "with the same Lean")
    typed(dt, "rfl")
    expect(wait_ready(dt, path) is not None, "and a command gets its result")


PREFS = f"/data/data/{PKG}/shared_prefs/app.xml"


def path_after_start(clear=False):
    adb(S, "shell", "am", "force-stop", PKG)
    dt = launch(clear=clear)
    time.sleep(2)
    return dt, dt.eval("location.pathname")


def t_resume():
    """The app opens on the client's last page: a level after a force stop, the world map, the
    list of games; a level after Android killed the app in the background (it loads, with a new
    Lean); a level that an update removed gives its world map, a game that is gone the list.
    Rotation, and Lean gone while the app was in the background, keep the page as it is."""
    dt = api(launch(clear=True))
    st, iid = start(dt, ROBO)
    poll_phases(dt, iid)
    level = f"{ROBO_W}/babylon/5"
    dt = open_level(dt, level)
    expect(wait_ready(dt, level) is not None, "Babylon 5 loads")
    dt, p = path_after_start()
    expect(p == level, f"after a force stop: the level ({p})")
    expect(wait_ready(dt, level) is not None, "and it loads")
    go(dt, ROBO_W)
    time.sleep(2)
    dt, p = path_after_start()
    expect(p == ROBO_W, f"the world map ({p})")
    go(dt, "/")
    time.sleep(2)
    dt, p = path_after_start()
    expect(p == "/", f"the list of games ({p})")

    level = f"{ROBO_W}/babylon/4"
    dt = open_level(dt, level)
    wait_ready(dt, level)
    adb(S, "shell", "input", "keyevent", "3")  # home
    time.sleep(2)
    adb(S, "shell", "am", "kill", PKG)
    time.sleep(2)
    gone = not adb(S, "shell", "pidof", PKG, check=False).strip()
    dt = launch()
    p = dt.eval("location.pathname")
    expect(gone and p == level, f"killed in the background: the level again ({gone}, {p})")
    typed(dt, "rfl")
    expect(wait_ready(dt, level) is not None, "it loads and checks, with a new Lean")

    dt.eval("window.__marker = 7; true")
    adb(S, "shell", "settings", "put", "system", "accelerometer_rotation", "0")
    for rot in ["1", "0"]:
        adb(S, "shell", "settings", "put", "system", "user_rotation", rot)
        time.sleep(3)
    dt = DevTools(S)
    expect(dt.eval("window.__marker") == 7 and dt.eval("location.pathname") == level, "rotation keeps the page")

    adb(S, "shell", "input", "keyevent", "3")
    time.sleep(1)
    for pid, _, k in lean_tree():
        if k == "server":
            sh(f"kill -9 {pid}")
    time.sleep(1)
    adb(S, "shell", "am", "start", "-n", f"{PKG}/.MainActivity")
    time.sleep(3)
    dt = DevTools(S)
    expect(dt.eval("window.__marker") == 7, "Lean gone in the background: back at the same page")
    typed(dt, "rfl")
    expect(wait_ready(dt, level) is not None, "a command gets its result")

    def saved(route):
        adb(S, "shell", "am", "force-stop", PKG)
        sh(f"d=/data/data/{PKG}; u=$(stat -c %u $d); mkdir -p $d/shared_prefs && printf '%s' "
           f"\"<?xml version='1.0' encoding='utf-8' standalone='yes' ?><map><string name=\\\"page\\\">{route}</string></map>\" "
           f"> {PREFS} && chown $u:$u $d/shared_prefs {PREFS} && chmod 660 {PREFS}; restorecon -R $d/shared_prefs 2>/dev/null")
        print(sh(f"cat {PREFS}"))
        dt = launch()
        time.sleep(2)
        return dt.eval("location.pathname")
    p = saved(f"{ROBO_W}/babylon/99")
    expect(p == ROBO_W, f"a level an update removed: the world map ({p})")
    p = saved("/g/someone/gone/w/1")
    expect(p == "/", f"a game no longer there: the list of games ({p})")
    p = saved("/g/hhu-adam/../robo")
    expect(p == "/", f"a malformed route: the list of games ({p})")


if __name__ == "__main__":
    {"fresh": t_fresh, "robo": t_robo, "switch": t_switch, "concurrent": t_concurrent,
     "interrupt": t_interrupt, "storage": t_storage, "record-kill": t_record_kill,
     "rollback-kill": t_rollback_kill, "recreate": t_recreate, "fail-retry": t_fail_retry,
     "upgrade-interrupted": t_upgrade_interrupted, "all-games": t_all_games,
     "upgrade-full": t_upgrade_full, "solve": t_solve, "world-map": t_world_map, "catalog": t_catalog,
     "goal-tabs": t_goal_tabs, "errors": t_errors, "lost-retry": t_lost_retry,
     "inventory-names": t_inventory_names, "inventory-insert": t_inventory_insert,
     "inventory-docs": t_inventory_docs,
     "truth-tables": t_truth_tables, "logic-solutions": t_logic_solutions,
     "logic-translations": t_logic_translations, "copy": t_copy, "sideways": t_sideways,
     "lost-instance": t_lost_instance, "crash-loop": t_crash_loop, "worker-crash": t_worker_crash,
     "level-switch": t_level_switch, "prepare": t_prepare, "timeout": t_timeout,
     "single-doc": t_single_doc, "loading-view": t_loading_view, "fence": t_fence,
     "trim": t_trim, "docs": t_docs, "resume": t_resume}[sys.argv[1]](*sys.argv[2:])
    print("FAILED:" if failed else "all expectations met", failed if failed else "")
    sys.exit(1 if failed else 0)
