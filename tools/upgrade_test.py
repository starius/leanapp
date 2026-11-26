#!/usr/bin/env python3
"""Upgrade test: install OLD, make progress through the UI (ui_test.py), upgrade in place to NEW,
then check that the progress survived, that the old content was replaced (and how much storage
it takes), and that proof checks, including hover information, work.

  upgrade_test.py OLD.apk NEW.apk     (run next to device_test.py and ui_test.py, on the host
                                       of a redroid container named "redroid")
"""
import json, subprocess, sys, time
sys.path.insert(0, ".")
from device_test import DevTools, adb, PKG

S = "127.0.0.1:5555"
DATA = f"/data/data/{PKG}"


def storage():
    """Sizes of the unpacked content (files/content up to v0.2, files/lib since v0.3), the APK and
    the extracted native libraries. Needs
    root: runs inside the redroid container (`docker exec`), as the adb shell user cannot read
    app data."""
    return subprocess.run(["sudo", "docker", "exec", "redroid", "sh", "-c",
                           f"du -sm {DATA}/files/content {DATA}/files/lib /data/app/*/{PKG}*/base.apk "
                           f"/data/app/*/{PKG}*/lib 2>&1"], capture_output=True, text=True).stdout


def wait_prepared(t0, what):
    while True:
        if "webview_devtools_remote" in adb(S, "shell", "cat", "/proc/net/unix"):
            break
        if "FATAL" in adb(S, "logcat", "-d", "-s", "AndroidRuntime:E"):
            sys.exit(f"{what}: app crashed")
        if time.time() - t0 > 900:
            sys.exit(f"{what}: timeout")
        time.sleep(1)
    print(f"{what}: content prepared, WebView up after {time.time() - t0:.0f}s")
    time.sleep(4)


old, new = sys.argv[1], sys.argv[2]
adb(S, "uninstall", PKG, check=False)
print(adb(S, "install", old).strip())
adb(S, "logcat", "-c")
t0 = time.time()
adb(S, "shell", "am", "start", "-n", f"{PKG}/.MainActivity")
wait_prepared(t0, "old")
r = subprocess.run([sys.executable, "ui_test.py"], capture_output=True, text=True)
print("ui_test (old):", [l for l in r.stdout.splitlines() if l.startswith("after rfl")][:1])
dt = DevTools(S)
before = dt.eval("localStorage.getItem('game_progress')")
print("progress before upgrade:", (before or "")[:120])
print("storage before upgrade:\n" + storage())

print(adb(S, "install", "-r", new).strip())
adb(S, "logcat", "-c")
t0 = time.time()
adb(S, "shell", "am", "start", "-n", f"{PKG}/.MainActivity")
wait_prepared(t0, "new")
print("storage after upgrade:\n" + storage())
dt = DevTools(S)
after = dt.eval("localStorage.getItem('game_progress')")
same = bool(before) and json.loads(after or "null") == json.loads(before)
print("progress preserved:", same)
res = dt.eval(r"""(async () => {
  const game = 'leanprover-community/nng4'
  const inv = await (await fetch(`/api/data/${game}/inventory`)).json()
  const names = [...inv.tactics, ...inv.theorems, ...inv.definitions].map(t => t.name)
  const inst = await (await fetch(`/api/lean/start/${game}`, {method: 'POST'})).json()
  const out = []
  for (const [world, level, tactics, hovers] of [
      ['Tutorial', 1, ['rfl'], false],
      ['Addition', 1, ['induction n with d hd', 'rw [add_zero]', 'rfl', 'rw [add_succ, hd]', 'rfl'], true],
      ['Tutorial', 1, ['exact foo'], false]]) {
    const t = Date.now()
    const r = await fetch(`/api/lean/instances/${inst.id}/check`, {method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({world, level, difficulty: 2, inventory: names, tactics, hovers})})
    const j = await r.json()
    out.push({world, level, status: r.status, ms: Date.now() - t, completed: j.completed,
      hovers: (j.hovers || []).length, hoverDocs: (j.hoverDocs || []).length,
      firstDoc: (j.hoverDocs || [])[0] ? j.hoverDocs[0].slice(0, 80) : null,
      diagnostics: (j.steps || []).flatMap(s => s.diagnostics.map(d => d.message.slice(0, 80)))})
  }
  return out
})()""")
print(json.dumps(res, indent=1, ensure_ascii=False))
mem = adb(S, "shell", "for p in $(pidof liblean.so); do echo pid $p; "
          "grep -E 'VmRSS|RssAnon|RssFile' /proc/$p/status; grep -E '^Pss:' /proc/$p/smaps_rollup; done",
          check=False)
print(mem)
ok = same and res and res[0]["completed"] and res[1]["completed"] and not res[2]["completed"]
sys.exit(0 if ok else 1)
