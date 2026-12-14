#!/usr/bin/env python3
"""Lean console probe: runs the app's Lean (`liblean.so --server`, the libraries the app
installed) on an Android device the way a console would, and prints what each command gets.

A console session is one Lean document: a header (imports) and the commands entered so
far. A new command is appended; undo removes the last commands; Lean checks only what
changed. A restart starts a new server and opens the same source again.

Needs root on the device (`adb root`) and the app with its libraries installed (every game
opened once; `multigame_test.py all-games`). The app need not be running. With `--stock
GAME_DIR` it sends the same commands to stock Lean and the libraries of a game built with
Lake (`lake env`), for comparison.

    console_probe.py [--serial 127.0.0.1:5555 | --stock GAME_DIR] [--json OUT.json] [SCENARIO ...]

Scenarios: core (the acceptance sequence of PLAN.md §8 and more, no imports), mathlib
(MATHLIB_HEADER, the console's common parts of Mathlib; the app has neither all of Mathlib nor
Mathlib.Tactic), headers (the first answer for each kind of header), cancel (a command
that does not end), restart.
"""

import argparse
import json
import os
import re
import signal
import subprocess
import sys
import threading
import time

APP = "app.leanoffline"
FILES = f"/data/data/{APP}/files"
WORK = "/data/local/tmp/console-probe"
URI = f"file://{WORK}/Console.lean"


class Device:
    def __init__(self, serial):
        self.serial = serial

    def shell(self, cmd, check=True):
        r = subprocess.run(["adb", "-s", self.serial, "shell", cmd], capture_output=True, text=True,
                           stdin=subprocess.DEVNULL)
        if check and r.returncode != 0:
            raise RuntimeError(f"adb shell {cmd!r}: {r.returncode} {r.stderr.strip()}")
        return r.stdout

    def discover(self):
        apk = self.shell(f"pm path {APP}").strip().splitlines()[0].removeprefix("package:")
        native = apk.rsplit("/", 1)[0] + "/lib/arm64"
        root = f"{FILES}/lib/lean/4.36.0"
        pkgs = self.shell(f"ls {root}").split()
        names = {}
        for p in pkgs:
            name = p.split("@")[0]
            # GameServer and its i18n are the games' own: not part of a console
            if name in ("GameServer", "i18n"):
                continue
            if name in names:
                raise RuntimeError(f"two revisions of {name}: {names[name]}, {p}")
            names[name] = p
        if "core" not in names:
            raise RuntimeError(f"no core library in {root}")
        lean_path = [f"{root}/{names.pop('core')}"] + [f"{root}/{p}" for p in sorted(names.values())]
        return native, lean_path

    def workers(self, server_pid):
        """the server's child processes (its file workers): pid, memory (kB), CPU seconds"""
        ps = self.shell("ps -A -o PID,PPID", check=False).split()
        kids = [ps[i] for i in range(0, len(ps) - 1, 2) if ps[i + 1] == str(server_pid)]
        if not kids:
            return []
        out = self.shell(f"for p in {' '.join(kids)}; do "
                         f"echo $p $(grep -E '^(VmRSS|RssAnon|RssFile):' /proc/$p/status | tr -s ' ' | tr '\\n' ' ')"
                         f" cpu $(cut -d' ' -f14,15 /proc/$p/stat); done", check=False)
        res = []
        for line in out.strip().splitlines():
            parts = line.split()
            if not parts:
                continue
            d = {"pid": int(parts[0])}
            rest = parts[1:]
            if "cpu" in rest:
                i = rest.index("cpu")
                ticks = rest[i + 1:i + 3]
                if len(ticks) == 2:
                    d["cpu_s"] = (int(ticks[0]) + int(ticks[1])) / 100
                rest = rest[:i]
            for k, v in zip(rest[0::3], rest[1::3]):
                d[k.rstrip(":")] = int(v)
            res.append(d)
        return res

    def popen(self, native, lean_path):
        """`liblean.so --server` with the app's environment (LeanServer.spawn); prints its PID on stderr"""
        env = {
            "LEAN_PATH": ":".join(lean_path),
            "LD_LIBRARY_PATH": native,
            "LEAN_WORKER_PATH": f"{native}/liblean.so",
            "HOME": WORK,
            "TMPDIR": f"{WORK}/tmp",
            "TZ": f":{FILES}/tz/UTC",
        }
        # not `env K=V CMD`: the app's install path contains `=`
        exports = "; ".join(f"export {k}='{v}'" for k, v in env.items())
        cmd = (f"mkdir -p {WORK}/tmp && cd {WORK} && unset LEAN_SYSROOT LAKE; {exports}; echo PID $$ >&2; "
               f"exec '{native}/liblean.so' --server")
        return subprocess.Popen(["adb", "-s", self.serial, "shell", "-T", cmd],
                                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    def kill(self, server):
        if server.pid:
            self.shell(f"kill -9 {server.pid}; pkill -9 -f 'liblean.so --worker {URI}'", check=False)
        server.proc.kill()


class Stock:
    """the reference: stock Lean and libraries of a game built with Lake, on this machine"""

    def __init__(self, game_dir):
        self.dir = game_dir

    def discover(self):
        return None, None

    def workers(self, server_pid):
        return []

    def popen(self, native, lean_path):
        # LEAN_PATH from Lake, run outside the game's folder and without LAKE: the server uses
        # LEAN_PATH and not the game's lakefile (its options), as in the app
        env = dict(os.environ)
        env.pop("LAKE", None)
        env["LEAN_PATH"] = subprocess.run(["lake", "env", "printenv", "LEAN_PATH"], cwd=self.dir, check=True,
                                          capture_output=True, text=True).stdout.strip()
        # the game's toolchain, not elan's default
        lean = subprocess.run(["elan", "which", "lean"], cwd=self.dir, check=True,
                              capture_output=True, text=True).stdout.strip()
        work = os.path.join(os.path.dirname(os.path.abspath(sys.argv[0])), "console-probe-work")
        os.makedirs(work, exist_ok=True)
        return subprocess.Popen(["sh", "-c", f"echo PID $$ >&2; exec '{lean}' --server"], cwd=work, env=env,
                                start_new_session=True,
                                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    def kill(self, server):
        try:
            os.killpg(server.proc.pid, signal.SIGKILL)
        except OSError:
            pass


class Server:
    """a Lean language server, LSP over its stdio"""

    def __init__(self, dev, native, lean_path):
        self.dev = dev
        self.proc = dev.popen(native, lean_path)
        self.pid = None
        self.stderr = []
        self.next_id = 1
        self.responses = {}
        self.cond = threading.Condition()
        self.notifications = []
        threading.Thread(target=self._read_err, daemon=True).start()
        threading.Thread(target=self._read, daemon=True).start()
        t = time.time()
        while self.pid is None and time.time() - t < 30:
            time.sleep(0.05)
        if self.pid is None:
            raise RuntimeError(f"server did not start: {self.stderr}")

    def _read_err(self):
        for line in self.proc.stderr:
            s = line.decode(errors="replace").rstrip()
            m = re.match(r"PID (\d+)$", s)
            if m and self.pid is None:
                self.pid = int(m.group(1))
            else:
                self.stderr.append(s)

    def _read(self):
        f = self.proc.stdout
        while True:
            length = None
            while True:
                line = f.readline()
                if not line:
                    with self.cond:
                        self.cond.notify_all()
                    return
                line = line.strip()
                if not line:
                    break
                k, _, v = line.decode().partition(":")
                if k.lower() == "content-length":
                    length = int(v)
            msg = json.loads(f.read(length))
            now = time.time()
            if "id" in msg and "method" in msg:
                # a request from the server (e.g. client/registerCapability): accept it
                self._send({"jsonrpc": "2.0", "id": msg["id"], "result": None})
            elif "id" in msg:
                with self.cond:
                    self.responses[msg["id"]] = (now, msg)
                    self.cond.notify_all()
            else:
                with self.cond:
                    self.notifications.append((now, msg))
                    self.cond.notify_all()

    def _send(self, msg):
        data = json.dumps(msg).encode()
        self.proc.stdin.write(b"Content-Length: %d\r\n\r\n" % len(data) + data)
        self.proc.stdin.flush()

    def request(self, method, params, timeout=600):
        i = self.next_id
        self.next_id += 1
        self._send({"jsonrpc": "2.0", "id": i, "method": method, "params": params})
        end = time.time() + timeout
        with self.cond:
            while i not in self.responses:
                left = end - time.time()
                if left <= 0 or self.proc.poll() is not None:
                    return None
                self.cond.wait(min(left, 1))
            _, msg = self.responses.pop(i)
        if "error" in msg:
            raise RuntimeError(f"{method}: {msg['error']}")
        return msg.get("result")

    def notify(self, method, params):
        self._send({"jsonrpc": "2.0", "method": method, "params": params})

    def diagnostics(self, version):
        """the last diagnostics Lean published for VERSION of the document"""
        with self.cond:
            for _, m in reversed(self.notifications):
                p = m.get("params") or {}
                if m.get("method") == "textDocument/publishDiagnostics" and p.get("uri") == URI \
                        and p.get("version") == version:
                    return p["diagnostics"]
        return None

    def kill(self):
        try:
            self.dev.kill(self)
        except OSError:
            pass


SEVERITY = {1: "error", 2: "warning", 3: "info", 4: "hint"}


class Console:
    """a console session: header + commands, one Lean document"""

    def __init__(self, server, header=""):
        self.server = server
        self.header = header
        self.cells = []
        self.version = 0
        self.opened = False

    def text(self):
        parts = ([self.header] if self.header else []) + self.cells
        return "\n\n".join(parts) + "\n"

    def cell_lines(self, k):
        """first and last line of cell K"""
        line = (self.header.count("\n") + 2) if self.header else 0
        for c in self.cells[:k]:
            line += c.count("\n") + 2
        return line, line + self.cells[k].count("\n")

    def sync(self, timeout=600):
        """send the text, wait until Lean has checked it; seconds taken, or None on timeout"""
        self.version += 1
        t = time.time()
        if not self.opened:
            self.server.notify("textDocument/didOpen", {"textDocument": {
                "uri": URI, "languageId": "lean4", "version": self.version, "text": self.text()}})
            self.opened = True
        else:
            self.server.notify("textDocument/didChange", {
                "textDocument": {"uri": URI, "version": self.version},
                "contentChanges": [{"text": self.text()}]})
        r = self.server.request("textDocument/waitForDiagnostics", {"uri": URI, "version": self.version},
                                timeout=timeout)
        if r is None:
            return None
        dt = time.time() - t
        # the last diagnostics of this version come before the response; allow for reordering
        time.sleep(0.1)
        return dt

    def messages(self, k=None):
        diags = self.server.diagnostics(self.version) or []
        if k is None:
            lo, hi = 0, 10 ** 9
        else:
            lo, hi = self.cell_lines(k)
        res = []
        for d in diags:
            line = d["range"]["start"]["line"]
            if lo <= line <= hi:
                res.append({"line": line, "severity": SEVERITY.get(d.get("severity"), "?"),
                            "message": d["message"]})
        return res

    def append(self, cell, timeout=600):
        self.cells.append(cell)
        try:
            dt = self.sync(timeout)
        except RuntimeError as e:
            # e.g. the file worker crashed: Lean's stderr says why
            time.sleep(1)
            return 0.0, [{"line": -1, "severity": "failed", "message": f"{e}\nstderr: " + "\n".join(self.server.stderr[-30:])}]
        return dt, (self.messages(len(self.cells) - 1) if dt is not None else None)

    def undo(self, n=1, timeout=600):
        del self.cells[-n:]
        return self.sync(timeout)

    def close(self):
        if self.opened:
            self.server.notify("textDocument/didClose", {"textDocument": {"uri": URI}})
            self.opened = False


def start(dev, native, lean_path):
    s = Server(dev, native, lean_path)
    s.request("initialize", {"processId": None, "rootUri": None, "capabilities": {}})
    s.notify("initialized", {})
    return s


def show(cell, dt, msgs, out):
    print("-" * 72)
    print(cell)
    if dt is None:
        print("   [no answer: timed out]")
    else:
        print(f"   [{dt:.2f} s]")
        for m in msgs:
            text = m["message"].replace("\n", "\n      ")
            print(f"   {m['severity']}: {text}")
    out.append({"cell": cell, "seconds": dt, "messages": msgs})
    sys.stdout.flush()


CORE = [
    "def double (n : Nat) := n + n",
    "#eval double 21",
    "#check double",
    "#print double",
    "example : double 3 = 6 := by\n  rfl",
    "#eval doubel 21",
    "example (n : Nat) : double n = 2 * n := by\n  skip",
    "theorem half_done : double 1 = 2 := by\n  sorry",
    "example : ∀ x : Nat, x + 0 = x := fun x ↦ rfl",
    '#eval "∀ε>0, ∃δ>0".length',
    '#eval IO.println "printed by IO"',
    "theorem double_eq (n : Nat) : double n = n + n := rfl",
    "#print axioms double_eq",
    "theorem uses_core (a b : Nat) : a + b = b + a := Nat.add_comm a b",
    "#print axioms uses_core",
    "#print Nat.add_comm",
    "example (a b : Nat) (h : a ≤ b) : a < b + 1 := by omega",
    "example : 2 ^ 10 = 1024 := by decide",
    "def fib : Nat → Nat\n  | 0 => 0\n  | 1 => 1\n  | n + 2 => fib n + fib (n + 1)",
    "#eval (List.range 15).map fib",
]

# the console's "common parts of Mathlib" (console/src/main.js)
MATHLIB_HEADER = "\n".join("import " + m for m in [
    "Mathlib.Tactic.Common", "Mathlib.Tactic.Linarith", "Mathlib.Tactic.NormNum", "Mathlib.Tactic.Positivity",
    "Mathlib.Tactic.Ring", "Mathlib.Tactic.FieldSimp", "Mathlib.Tactic.IntervalCases", "Mathlib.Tactic.GCongr",
    "Mathlib.Data.Real.Basic", "Mathlib.Data.Nat.Factorial.Basic", "Mathlib.Algebra.BigOperators.Group.Finset.Basic"])

MATHLIB = [
    "#eval Nat.factorial 10",
    "example : Nat.factorial 4 = 24 := by decide",
    "example (a b : ℕ) : (a + b) ^ 2 = a ^ 2 + 2 * a * b + b ^ 2 := by ring",
    "example (x : ℝ) (hx : 0 < x) : 0 < x ^ 2 + x := by positivity",
    "example : (17 : ℤ) ∣ 289 := by norm_num",
    "example (a b c : ℝ) (h₁ : a < b) (h₂ : b ≤ c) : a < c := by linarith",
    "#check Finset.sum_range_succ",
    "#eval (Finset.range 10).sum id",
    "theorem sq_nonneg' (x : ℝ) : 0 ≤ x ^ 2 := sq_nonneg x",
    "#print axioms sq_nonneg'",
    "example (s t : Set ℕ) : s ∩ t ⊆ s := by\n  intro x hx\n  exact hx.1",
    "example (n : ℕ) : n < 2 ^ n := by\n  exact?",
]


def scenario_core(dev, native, lp, out):
    s = start(dev, native, lp)
    c = Console(s)
    res = []
    for cell in CORE:
        dt, msgs = c.append(cell)
        show(cell, dt, msgs, res)
    # undo the last two commands, then check that the session still has `double`
    dt = c.undo(2)
    print(f"undo 2 -> [{dt:.2f} s]")
    dt, msgs = c.append("#check double")
    show("#check double", dt, msgs, res)
    # undo everything (reset): `double` is gone
    c.cells = []
    c.sync()
    dt, msgs = c.append("#check double")
    show("#check double  (after undoing everything)", dt, msgs, res)
    out["core"] = {"cells": res, "memory": dev.workers(s.pid)}
    c.close()
    s.kill()


def scenario_mathlib(dev, native, lp, out, header=MATHLIB_HEADER):
    s = start(dev, native, lp)
    c = Console(s, header)
    t0 = c.sync()
    print(f"{header}: first answer after {t0:.2f} s; header messages: {c.messages()}")
    mem = dev.workers(s.pid)
    print(f"   worker memory (kB): {mem}")
    res = []
    for cell in MATHLIB:
        dt, msgs = c.append(cell, timeout=300)
        show(cell, dt, msgs, res)
    out["mathlib"] = {"header": header, "import_seconds": t0, "memory_after_import": mem,
                      "memory_end": dev.workers(s.pid), "cells": res}
    c.close()
    s.kill()


def scenario_headers(dev, native, lp, out):
    """time to the first answer for each kind of header, each with a new server"""
    res = []
    for header in ["", "import Mathlib.Order.Basic", "import Mathlib.Data.Real.Basic", MATHLIB_HEADER,
                   "import Mathlib.Tactic", "import Mathlib", "import Mathlib.NoSuchModule"]:
        s = start(dev, native, lp)
        c = Console(s, header)
        t = c.sync()
        dt, msgs = c.append("#eval 1 + 1")
        mem = dev.workers(s.pid)
        print(f"{header or '(no imports)'}: header {t:.2f} s, then `#eval 1 + 1` {dt:.2f} s -> {msgs}; "
              f"header messages {c.messages(None)[:1]}; memory {mem}")
        res.append({"header": header, "seconds": t, "eval_seconds": dt, "messages": msgs,
                    "header_messages": c.messages(None), "memory": mem})
        c.close()
        s.kill()
    out["headers"] = res


def scenario_cancel(dev, native, lp, out):
    """a command that does not end, then undo: does the session answer again?"""
    res = []
    for name, loop in [
        ("pure loop", "partial def spin (n : Nat) : Nat := spin (n + 1)\n\n#eval spin 0"),
        ("IO.sleep", "#eval (IO.sleep 600000 : IO Unit)"),
        ("elaboration", "example : (List.range 100000).length = 100000 := by decide"),
    ]:
        s = start(dev, native, lp)
        c = Console(s)
        c.append("def double (n : Nat) := n + n")
        c.cells.append(loop)
        c.version += 1
        s.notify("textDocument/didChange", {"textDocument": {"uri": URI, "version": c.version},
                                            "contentChanges": [{"text": c.text()}]})
        r = s.request("textDocument/waitForDiagnostics", {"uri": URI, "version": c.version}, timeout=8)
        ended_alone = r is not None
        msgs_loop = c.messages(len(c.cells) - 1) if ended_alone else None
        # undo it and enter a new command
        c.cells.pop()
        dt, msgs = c.append("#eval double 21", timeout=30)
        w1 = dev.workers(s.pid)
        time.sleep(3)
        w2 = dev.workers(s.pid)
        busy = [round(b.get("cpu_s", 0) - a.get("cpu_s", 0), 2) for a in w1 for b in w2 if a["pid"] == b["pid"]]
        print(f"{name}: ended by itself within 8 s: {ended_alone} {msgs_loop or ''}; "
              f"after undo, `#eval double 21` -> {('%.2f s' % dt) if dt is not None else 'no answer in 30 s'} {msgs}")
        print(f"   CPU seconds of each worker in the 3 s after the undo: {busy}")
        entry = {"name": name, "ended_alone": ended_alone, "loop_messages": msgs_loop, "cpu_3s_after_undo": busy,
                 "undo_eval_seconds": dt, "undo_eval_messages": msgs}
        if dt is None:
            # close the document: does Lean end its worker?
            workers = dev.workers(s.pid)
            c.close()
            time.sleep(5)
            after = dev.workers(s.pid)
            entry["workers_before_close"] = workers
            entry["workers_5s_after_close"] = after
            print(f"   workers before didClose {workers}, 5 s after {after}")
        res.append(entry)
        s.kill()
    out["cancel"] = res


def scenario_restart(dev, native, lp, out, header=MATHLIB_HEADER):
    """end the server, start a new one and open the saved source again"""
    s = start(dev, native, lp)
    c = Console(s, header)
    c.sync()
    for cell in ["def double (n : Nat) := n + n", "theorem double_eq (n : ℕ) : double n = 2 * n := by\n  unfold double\n  ring"]:
        c.append(cell)
    cells = list(c.cells)
    s.kill()
    t = time.time()
    s2 = start(dev, native, lp)
    c2 = Console(s2, header)
    c2.cells = cells
    dt = c2.sync()
    total = time.time() - t
    dt2, msgs = c2.append("#eval double 21")
    print(f"restart with {header!r} and {len(cells)} commands: answer after {total:.2f} s "
          f"(document {dt:.2f} s); messages {c2.messages(None)}; `#eval double 21` -> {msgs}")
    out["restart"] = {"header": header, "seconds": total, "messages": c2.messages(None), "eval": msgs}
    c2.close()
    s2.kill()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--serial", default="127.0.0.1:5555")
    ap.add_argument("--json")
    ap.add_argument("--stock", metavar="GAME_DIR",
                    help="run the commands with stock Lean and the libraries of GAME_DIR (lake env) instead")
    ap.add_argument("scenarios", nargs="*", default=["core", "mathlib", "headers", "cancel", "restart"])
    a = ap.parse_args()
    if a.stock:
        dev = Stock(a.stock)
        native, lp = dev.discover()
    else:
        dev = Device(a.serial)
        native, lp = dev.discover()
        print("engine:", native)
        print("LEAN_PATH:", ":".join(lp))
        print(dev.shell("getprop ro.product.cpu.abi; getprop ro.build.version.release; nproc; "
                        "grep MemTotal /proc/meminfo").strip())
    out = {}
    for name in a.scenarios:
        print("=" * 72, name)
        sys.stdout.flush()
        globals()["scenario_" + name](dev, native, lp, out)
    if a.json:
        with open(a.json, "w") as f:
            json.dump(out, f, indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main()
