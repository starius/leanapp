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
                                 upgraded to NEW whose bundles differ: recovery, consistent
                                 files, Robo works
Each prints its observations and exits 1 on a failed expectation.
"""
import json, re, subprocess, sys, time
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
  async check(id, game, world, level, tactics) {
    const t = Date.now()
    const r = await fetch(`/api/lean/instances/${id}/check`, {method: 'POST', headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({world, level, difficulty: 2, inventory: await this.inv(game), tactics})})
    const text = await r.text(); let j = null; try { j = JSON.parse(text) } catch (e) {}
    return {status: r.status, ms: Date.now() - t, completed: j && j.completed, error: r.status !== 200 ? text.slice(0, 300) : undefined,
      diagnostics: j && j.steps ? j.steps.flatMap(s => s.diagnostics.map(d => d.message.slice(0, 100))) : undefined}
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


def robo_reference(world, level):
    """The reference solution, as diff_check.py extracts it, from the installed level file."""
    meta = json.loads(sh(f"cat {LIB}/games/hhu-adam/robo/.lake/gamedata/level__{world}__{level}.json"))
    src = sh(f"cat '{LIB}/games/hhu-adam/robo/{meta['module'].replace('.', '/')}.lean'")
    from diff_check import reference_solution
    return reference_solution(src)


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
    typed = dt.eval(r"""(async (text) => {
      const input = document.querySelector('input[type=text], textarea, [contenteditable=true]')
      if (!input) return 'no input'
      input.focus()
      if (input.isContentEditable) document.execCommand('insertText', false, text)
      else { const set = Object.getOwnPropertyDescriptor(input.__proto__, 'value').set; set.call(input, text); input.dispatchEvent(new Event('input', {bubbles: true})) }
      await new Promise(r => setTimeout(r, 300))
      const btn = [...document.querySelectorAll('button')].find(b => /Execute/.test(b.innerText))
      if (!btn) return 'no button'; btn.click(); return 'clicked' })""" + f"({json.dumps(ref[0])})")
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
    expect(any(f.endswith(".journal") for f in out.split()), "killed while a journal existed")
    robo_sha_old = json.loads(sh(f"cat {LIB}/.bundles/games__hhu-adam__robo.tar.zst.json"))["sha256"]
    print(adb(S, "install", "-r", new).strip())
    dt = api(launch())
    names = sh(f"ls {LIB}/.bundles").split()
    expect(not any(n.endswith(".journal") for n in names), "recovery removed the journal")
    robo_sha_new = json.loads(sh(f"cat {LIB}/.bundles/games__hhu-adam__robo.tar.zst.json"))["sha256"]
    expect(robo_sha_new != robo_sha_old, "the changed Robo bundle was replaced")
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
     "upgrade-interrupted": t_upgrade_interrupted}[sys.argv[1]](*sys.argv[2:])
    print("FAILED:" if failed else "all expectations met", failed if failed else "")
    sys.exit(1 if failed else 0)
