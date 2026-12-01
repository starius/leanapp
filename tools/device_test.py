#!/usr/bin/env python3
"""End-to-end test of the APK on an Android device/container reachable through adb.

Installs the APK, launches it, waits for the first-launch content preparation, then
drives the lean4game client inside the WebView via the Chrome DevTools protocol:
starts a Lean instance through the app's bridge and checks real proofs.
Requires a build with WebView debugging enabled (LEANAPP_WEBVIEW_DEBUG=true).

  device_test.py --apk APP.apk [--serial 127.0.0.1:5555] [--shots DIR] [--skip-install]
"""
import argparse, json, os, re, subprocess, sys, time
import websocket  # python3-websocket

PKG = "app.leanoffline"


def adb(serial, *args, check=True, capture=True):
    r = subprocess.run(["adb", "-s", serial, *args], stdin=subprocess.DEVNULL,
                       capture_output=capture, text=True)
    if check and r.returncode != 0:
        raise RuntimeError(f"adb {args}: {r.stderr}")
    return r.stdout


class DevTools:
    """The page of the app's WebView whose URL `want` accepts; by default the game's, not the
    offline documentation's (DocsActivity has a WebView of its own)."""
    def __init__(self, serial, port=9222, want=lambda url: "/mathlib4_docs" not in url):
        pid = adb(serial, "shell", "pidof", PKG).strip().split()[0]
        sockets = adb(serial, "shell", "cat", "/proc/net/unix")
        names = re.findall(r"@(webview_devtools_remote_\d+)", sockets)
        name = f"webview_devtools_remote_{pid}" if f"webview_devtools_remote_{pid}" in names else names[-1]
        adb(serial, "forward", f"tcp:{port}", f"localabstract:{name}")
        import urllib.request
        pages = json.load(urllib.request.urlopen(f"http://127.0.0.1:{port}/json"))
        page = next(p for p in pages if p.get("type") == "page" and want(p.get("url", "")))
        self.ws = websocket.create_connection(page["webSocketDebuggerUrl"], timeout=600,
                                              suppress_origin=True)
        self.n = 0

    def eval(self, expr, timeout=600):
        self.n += 1
        self.ws.send(json.dumps({"id": self.n, "method": "Runtime.evaluate", "params": {
            "expression": expr, "awaitPromise": True, "returnByValue": True, "userGesture": True,
            "timeout": timeout * 1000}}))
        while True:
            msg = json.loads(self.ws.recv())
            if msg.get("id") == self.n:
                res = msg.get("result", {})
                if "exceptionDetails" in res:
                    raise RuntimeError(json.dumps(res["exceptionDetails"])[:2000])
                return res.get("result", {}).get("value")


CHECK_JS = r"""
(async () => {
  const game = 'leanprover-community/nng4'
  const t0 = Date.now()
  const start = await fetch(`/api/lean/start/${game}`, {method: 'POST'})
  const inst = await start.json()
  const out = {start: start.status, id: inst.id, checks: []}
  const check = async (world, level, tactics) => {
    const c0 = Date.now()
    const r = await fetch(`/api/lean/instances/${inst.id}/check`, {
      method: 'POST', headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({world, level, difficulty: 2, inventory: INVENTORY, tactics})})
    const text = await r.text()
    let body = null
    try { body = JSON.parse(text) } catch (e) { body = text }
    out.checks.push({world, level, tactics, status: r.status, ms: Date.now() - c0,
      completed: body && body.completed,
      goals: body && body.steps && body.steps.map(s => s.goals.map(g => g.type)),
      hints: body && body.steps && body.steps[0] && body.steps[0].goals[0] && body.steps[0].goals[0].hints.map(h => h.text.slice(0, 60)),
      diagnostics: body && body.steps && body.steps.flatMap(s => s.diagnostics.map(d => d.message.slice(0, 120))),
      error: r.status !== 200 ? text.slice(0, 500) : undefined})
  }
  await check('Tutorial', 1, ['rfl'])
  await check('Tutorial', 1, ['simp'])
  await check('Tutorial', 2, ['rw [h]'])
  await check('Tutorial', 2, ['rw [h]', 'rfl'])
  await check('Tutorial', 1, ['exact foo'])
  const s = await (await fetch(`/api/lean/instances/${inst.id}`)).json()
  out.instance = s
  out.totalMs = Date.now() - t0
  return out
})()
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apk")
    ap.add_argument("--serial", default="127.0.0.1:5555")
    ap.add_argument("--shots", default="shots")
    ap.add_argument("--skip-install", action="store_true")
    a = ap.parse_args()
    s = a.serial
    os.makedirs(a.shots, exist_ok=True)

    def shot(name):
        with open(os.path.join(a.shots, name + ".png"), "wb") as f:
            f.write(subprocess.run(["adb", "-s", s, "exec-out", "screencap", "-p"],
                                   stdin=subprocess.DEVNULL, capture_output=True).stdout)

    if not a.skip_install:
        adb(s, "uninstall", PKG, check=False)
        t = time.time()
        print(adb(s, "install", "-r", a.apk).strip(), f"({time.time()-t:.0f}s)")
    adb(s, "logcat", "-c")
    adb(s, "shell", "am", "force-stop", PKG)
    t = time.time()
    adb(s, "shell", "am", "start", "-W", "-n", f"{PKG}/.MainActivity")
    time.sleep(3)
    shot("01-prepare")
    # wait for the WebView page (content prepared)
    while True:
        log = adb(s, "logcat", "-d", "-s", "LeanContent:*", "LeanOffline:*", "AndroidRuntime:E")
        if "FATAL" in log:
            print(log)
            sys.exit("app crashed")
        units = adb(s, "shell", "cat", "/proc/net/unix")
        if "webview_devtools_remote" in units:
            break
        if time.time() - t > 900:
            sys.exit("timeout waiting for content preparation")
        time.sleep(3)
    print(f"content prepared + WebView up after {time.time()-t:.0f}s")
    time.sleep(5)
    shot("02-landing")
    dt = DevTools(s)
    print("title:", dt.eval("document.title"))
    print("landing text:", (dt.eval("document.body.innerText") or "")[:300].replace("\n", " | "))
    inv = dt.eval("fetch('/api/data/leanprover-community/nng4/inventory').then(r=>r.json()).then(j=>[...j.tactics,...j.theorems,...j.definitions].map(t=>t.name))")
    res = dt.eval(CHECK_JS.replace("INVENTORY", json.dumps(inv)))
    print(json.dumps(res, indent=1, ensure_ascii=False))
    # UI: open a level, switch language
    dt.eval("location.href='/g/leanprover-community/nng4/tutorial/1'; true")
    time.sleep(15)
    shot("03-level")
    print("level text:", (dt.eval("document.body.innerText") or "")[:400].replace("\n", " | "))
    dt2 = DevTools(s)
    dt2.eval("localStorage.setItem('i18nextLng','de'); location.reload(); true")
    time.sleep(10)
    shot("04-level-de")
    dt3 = DevTools(s)
    print("level text (de):", (dt3.eval("document.body.innerText") or "")[:400].replace("\n", " | "))
    dt3.eval("localStorage.setItem('i18nextLng','en'); true")
    mem = adb(s, "shell", "dumpsys", "meminfo", PKG, check=False)
    print("app PSS:", re.findall(r"TOTAL PSS:\s+(\d+)", mem) or re.findall(r"TOTAL\s+(\d+)", mem)[:1])
    ps = adb(s, "shell", "ps", "-A", "-o", "PID,RSS,NAME", check=False)
    print("lean processes:", [l for l in ps.splitlines() if "liblean" in l or "lean" in l.split()[-1:][0:1] and "leanoffline" not in l][:5])
    print(adb(s, "logcat", "-d", "-s", "LeanServer:*", "LeanLsp:*", "LeanApi:*", "LeanOffline:*")[-3000:])


if __name__ == "__main__":
    main()
