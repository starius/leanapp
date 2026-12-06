#!/usr/bin/env python3
"""Run a lean4game proof check exactly like the lean4game v4.36 server does.

Used to validate the app's Lake-less engine setup against upstream `lake serve`. `SharedSession`
checks levels the way the app does since v0.4.2: levels with the same imports in one document
(the rules of LevelDocuments.kt, mirrored by `header`, `imports` and `document_for`).

  check_level.py --game DIR --world W --level N --tactic 'rfl' [--tactic ...]
                 [--mode lake|lean] [--lean PATH] [--lean-path P1:P2] [--arg -Dx=y ...]

Prints the `Game.checkProof` result as JSON.
"""
import argparse, json, os, re, subprocess, sys, threading, time
from pathlib import Path

_IMPORT = re.compile(r"import[ \t]+([^\s]+?)[ \t]*(--.*)?")
_UNSUPPORTED = re.compile(r"(import|prelude|module|public|private|meta|/-)\b.*|/-.*")


def header(source):
    """LevelHeaders.header: the text up to the first character of the first command, if only
    `import M` lines, blank lines and line comments come before it; else None."""
    start = 0
    while start < len(source):
        nl = source.find("\n", start)
        end = len(source) if nl < 0 else nl + 1
        line = source[start:end].rstrip("\n\r")
        text = line.strip()
        # Kotlin's trim() and Python's strip() agree on the whitespace of these files (ASCII)
        if not text or text.startswith("--") or _IMPORT.fullmatch(text):
            pass
        elif _UNSUPPORTED.fullmatch(text):
            return None
        else:
            return source[:start + (len(line) - len(line.lstrip()))]
        start = end
    return None


def imports(source):
    """LevelHeaders.imports: the modules of the import lines of a supported header; else None"""
    h = header(source)
    if h is None:
        return None
    return [m.group(1) for m in (_IMPORT.fullmatch(l.strip()) for l in h.split("\n")) if m]


def module_of(game, f):
    return str(Path(f).relative_to(game).with_suffix("")).replace(os.sep, ".")


_canonical = {}


def document_for(game, source, source_file):
    """GameDocuments.documentFor: (key, file) of the document that checks this level"""
    game = Path(game).resolve()
    if game not in _canonical:
        by = {}
        files = sorted((game / "Game").rglob("*.lean")) + [f for f in [game / "Game.lean"] if f.is_file()]
        for f in files:
            imps = imports(f.read_text())
            if imps is None:
                continue
            m = module_of(game, f)
            if tuple(imps) not in by or m < by[tuple(imps)][0]:
                by[tuple(imps)] = (m, f)
        _canonical[game] = {k: f for k, (m, f) in by.items()}
    imps = imports(source)
    if imps is None or tuple(imps) not in _canonical[game]:
        return "module:" + str(source_file), Path(source_file)
    return "imports:" + " ".join(imps), _canonical[game][tuple(imps)]


def level_document(game, world, level_no, tactics, difficulty=2, inventory=()):
    """The virtual document of a check as lean4game builds it: (text, proof start line, lines of
    each step, game name, source text, source file)"""
    game = Path(game).resolve()
    gd = game / ".lake" / "gamedata"
    level = json.loads((gd / f"level__{world}__{level_no}.json").read_text())
    gname = json.loads((gd / "game.json").read_text())["name"]
    src_file = game / (level["module"].replace(".", "/") + ".lean")
    original = src_file.read_text()
    steps = [t.rstrip().split("\n") for t in tactics]
    steps = [s for s in steps if any(l.strip() for l in s)]
    block = "\n".join("  " + l for s in steps for l in s)
    invf = "[" + ", ".join(json.dumps(n) for n in inventory) + "]"
    head = ("import GameServer\n" + original + "\n\n" +
            f'Runner "{gname}" "{world}" {level_no} (difficulty := {difficulty}) '
            f"(inventory := {invf}) := by\n")
    return head + block + "\n", len(head.split("\n")) - 1, [len(s) for s in steps], gname, original, src_file


class Lsp:
    def __init__(self, cmd, cwd, env):
        self.p = subprocess.Popen(cmd, cwd=cwd, env=env, stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.next_id = 1
        self.pending = {}
        self.lock = threading.Lock()
        threading.Thread(target=self._read, daemon=True).start()
        threading.Thread(target=self._stderr, daemon=True).start()

    def _stderr(self):
        for line in self.p.stderr:
            sys.stderr.write("[lean] " + line.decode(errors="replace"))

    def _read(self):
        f = self.p.stdout
        while True:
            headers = {}
            while True:
                line = f.readline()
                if not line:
                    return
                line = line.decode().strip()
                if not line:
                    break
                k, v = line.split(":", 1)
                headers[k.lower()] = v.strip()
            body = json.loads(f.read(int(headers["content-length"])))
            if "id" in body and "method" in body:  # server -> client request
                self._send({"jsonrpc": "2.0", "id": body["id"], "result": None})
            elif "id" in body:
                ev = self.pending.pop(body["id"], None)
                if ev:
                    ev[1].append(body)
                    ev[0].set()

    def _send(self, msg):
        data = json.dumps(msg).encode()
        with self.lock:
            self.p.stdin.write(b"Content-Length: %d\r\n\r\n" % len(data) + data)
            self.p.stdin.flush()

    def request(self, method, params, timeout=600):
        i = self.next_id
        self.next_id += 1
        ev = (threading.Event(), [])
        self.pending[i] = ev
        self._send({"jsonrpc": "2.0", "id": i, "method": method, "params": params})
        if not ev[0].wait(timeout):
            raise TimeoutError(method)
        r = ev[1][0]
        if "error" in r:
            raise RuntimeError(json.dumps(r["error"]))
        return r.get("result")

    def notify(self, method, params):
        self._send({"jsonrpc": "2.0", "method": method, "params": params})

    def close(self):
        """End the server: close its stdin, then kill the process. A server started through adb or
        sudo (device_lean.py) is not the process killed, and ends when its stdin closes."""
        try:
            self.p.stdin.close()
        except OSError:
            pass
        self.p.kill()
        self.p.wait()


def run_check(game, world, level_no, tactics, difficulty=2, mode="lake", lean="lean",
              lean_path="", src_path="", cwd=None, args=(), hovers=False, inventory=()):
    """Check `tactics` (one string per step) and return (result, load seconds, rpc seconds).

    `inventory` is what the client sends: the names of the items its player has unlocked (the
    new items of every level they completed). For a player who completed the levels before this
    one, the level's unlocked items (diff_check.level_inventory)."""
    game = Path(game).resolve()
    content, start_line, step_lines, gname, _, src_file = level_document(
        game, world, level_no, tactics, difficulty, list(inventory))
    uri = src_file.as_uri()

    env = dict(os.environ)
    if mode == "lake":
        cmd, cwd = ["lake", "serve", "--"], str(game)
    else:
        cmd = [lean, "--server"] + list(args)
        cwd = cwd or "/"
        env["LEAN_PATH"] = lean_path
        if src_path:
            env["LEAN_SRC_PATH"] = src_path
        env.pop("LAKE", None)
    t0 = time.time()
    lsp = Lsp(cmd, cwd, env)
    try:
        lsp.request("initialize", {"processId": os.getpid(), "rootUri": None, "capabilities": {}})
        lsp.notify("initialized", {})
        lsp.notify("textDocument/didOpen", {
            "textDocument": {"uri": uri, "languageId": "lean4", "version": 1, "text": content},
            "dependencyBuildMode": "never"})
        lsp.request("textDocument/waitForDiagnostics", {"uri": uri, "version": 1})
        t1 = time.time()
        sid = lsp.request("$/lean/rpc/connect", {"uri": uri})["sessionId"]
        res = lsp.request("$/lean/rpc/call", {
            "textDocument": {"uri": uri}, "position": {"line": start_line, "character": 0},
            "sessionId": sid, "method": "Game.checkProof",
            "params": {"gameId": gname, "worldId": world, "levelId": level_no,
                       "proofStartLine": start_line, "stepLines": step_lines,
                       "hovers": hovers}})
        return res, t1 - t0, time.time() - t1
    finally:
        lsp.close()


class SharedSession:
    """One Lean server checking levels as the app does: a document per import header (see
    `document_for`), changed in place for the next level or proof, at most `max_docs` open (the
    least recently used is closed)."""

    def __init__(self, game, lean, lean_path, src_path, args=(), max_docs=2):
        self.game = Path(game).resolve()
        env = dict(os.environ)
        env["LEAN_PATH"] = lean_path
        env["LEAN_SRC_PATH"] = src_path or str(self.game)
        env.pop("LAKE", None)
        self.lsp = Lsp([lean, "--server"] + list(args), str(self.game), env)
        self.lsp.request("initialize", {"processId": os.getpid(), "rootUri": None, "capabilities": {}})
        self.lsp.notify("initialized", {})
        self.docs = {}  # key -> [uri, version, text], least recently used first
        self.max_docs = max_docs

    def check(self, world, level_no, tactics, difficulty=2, hovers=False, inventory=()):
        content, start_line, step_lines, gname, source, src_file = level_document(
            self.game, world, level_no, tactics, difficulty, list(inventory))
        key, f = document_for(self.game, source, src_file)
        uri = Path(f).as_uri()
        d = self.docs.pop(key, None)
        if d is None:
            d = [uri, 1, content]
            self.lsp.notify("textDocument/didOpen", {
                "textDocument": {"uri": uri, "languageId": "lean4", "version": 1, "text": content},
                "dependencyBuildMode": "never"})
        elif d[2] != content:
            d[1] += 1
            d[2] = content
            self.lsp.notify("textDocument/didChange", {"textDocument": {"uri": uri, "version": d[1]},
                                                       "contentChanges": [{"text": content}]})
        self.docs[key] = d
        while len(self.docs) > self.max_docs:
            old = next(iter(self.docs))
            self.lsp.notify("textDocument/didClose", {"textDocument": {"uri": self.docs.pop(old)[0]}})
        try:
            self.lsp.request("textDocument/waitForDiagnostics", {"uri": uri, "version": d[1]})
            sid = self.lsp.request("$/lean/rpc/connect", {"uri": uri})["sessionId"]
            return self.lsp.request("$/lean/rpc/call", {
                "textDocument": {"uri": uri}, "position": {"line": start_line, "character": 0},
                "sessionId": sid, "method": "Game.checkProof",
                "params": {"gameId": gname, "worldId": world, "levelId": level_no,
                           "proofStartLine": start_line, "stepLines": step_lines, "hovers": hovers}})
        except Exception:
            # as the app: a fresh document for the next check
            self.docs.pop(key, None)
            self.lsp.notify("textDocument/didClose", {"textDocument": {"uri": uri}})
            raise

    def close(self):
        self.lsp.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--game", required=True)
    ap.add_argument("--world", required=True)
    ap.add_argument("--level", type=int, required=True)
    ap.add_argument("--tactic", action="append", default=[])
    ap.add_argument("--difficulty", type=int, default=2)
    ap.add_argument("--mode", choices=["lake", "lean"], default="lake")
    ap.add_argument("--lean", default="lean")
    ap.add_argument("--lean-path", default="")
    ap.add_argument("--src-path", default="")
    ap.add_argument("--cwd", default=None)
    ap.add_argument("--arg", action="append", default=[])
    ap.add_argument("--hovers", action="store_true")
    ap.add_argument("--inventory", action="append", default=[], help="an item the player has unlocked")
    a = ap.parse_args()
    res, t_load, t_rpc = run_check(a.game, a.world, a.level, a.tactic, a.difficulty, a.mode, a.lean,
                                   a.lean_path, a.src_path, a.cwd, a.arg, a.hovers, a.inventory)
    sys.stderr.write(f"[check] load+elab {t_load:.1f}s, rpc {t_rpc:.1f}s\n")
    print(json.dumps(res, indent=1, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
