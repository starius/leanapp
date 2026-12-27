"""The app's engine as a Python object, from liblean-offline.so (ios/engine/build.py --target linux)."""
import ctypes
import json
import os
import queue
import subprocess
import sys
import threading
import time
from ctypes import CFUNCTYPE, POINTER, c_char, c_char_p, c_int, c_size_t, c_uint64, c_void_p


class Callbacks(ctypes.Structure):
    READY = CFUNCTYPE(None, c_void_p, c_int)
    MESSAGE = CFUNCTYPE(None, c_void_p, c_int, POINTER(c_char), c_size_t)
    ENDED = CFUNCTYPE(None, c_void_p, c_int, c_char_p)
    PROGRESS = CFUNCTYPE(None, c_void_p, c_int, c_uint64, c_uint64)
    LOG = CFUNCTYPE(None, c_void_p, c_char_p)
    _fields_ = [("context", c_void_p), ("ready", READY), ("message", MESSAGE), ("ended", ENDED),
                ("progress", PROGRESS), ("log", LOG)]


def c_list(strings):
    return (c_char_p * (len(strings) + 1))(*[s.encode() for s in strings], None)


class Engine:
    """Calls `on_event` with the events that ios/app/main.mm sends to the pages, on the engine's threads"""

    def __init__(self, library, bundles, data, on_event):
        # Lean's interpreter looks compiled functions up in the global scope
        self.lib = ctypes.CDLL(str(library), mode=ctypes.RTLD_GLOBAL)
        self.lib.lo_init.restype = c_char_p
        self.lib.lo_init.argtypes = [c_char_p, c_char_p, Callbacks]
        self.lib.lo_send.argtypes = [c_int, c_char_p, c_size_t]
        self.callbacks = Callbacks(
            None,
            Callbacks.READY(lambda _, w: on_event({"type": "ready", "worker": w})),
            Callbacks.MESSAGE(lambda _, w, text, n: on_event(
                {"type": "message", "worker": w, "text": ctypes.string_at(text, n).decode()})),
            Callbacks.ENDED(lambda _, w, e: on_event({"type": "ended", "worker": w, "error": (e or b"").decode()})),
            Callbacks.PROGRESS(lambda _, w, done, total: on_event(
                {"type": "install", "worker": w, "done": done, "total": total})),
            Callbacks.LOG(lambda _, line: on_event({"type": "log", "text": line.decode(errors="replace")})))
        problem = self.lib.lo_init(str(bundles).encode(), str(data).encode(), self.callbacks)
        if problem:
            sys.exit(problem.decode())

    def start(self, worker, bundles, lean_path, options, directory):
        self.lib.lo_start(worker, c_list(bundles), c_list(lean_path), c_list(options), directory.encode())

    def send(self, worker, text):
        data = text.encode()
        self.lib.lo_send(worker, data, len(data))

    def stop(self, worker):
        self.lib.lo_stop(worker)

    def keep_only(self, bundles):
        self.lib.lo_keep_only(c_list(bundles))


class StockLean:
    """The same with the program `lean` and the unpacked content, to compare the answers"""

    def __init__(self, lean, tree, on_event):
        self.lean, self.tree, self.on_event, self.running = lean, tree, on_event, {}

    def start(self, worker, bundles, lean_path, options, directory):
        env = dict(os.environ, LEAN_PATH=":".join(f"{self.tree}/{p}" for p in lean_path))
        folder = self.tree / directory
        p = self.running[worker] = subprocess.Popen(
            [self.lean, "--worker", *(f"-D{o}" for o in options), "file:///document.lean"], env=env,
            cwd=folder if folder.is_dir() else self.tree, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        threading.Thread(target=self.read, args=(worker, p), daemon=True).start()
        self.on_event({"type": "ready", "worker": worker})

    def read(self, worker, p):
        while header := p.stdout.readline():
            if header.startswith(b"Content-Length:"):
                p.stdout.readline()
                self.on_event({"type": "message", "worker": worker, "text": p.stdout.read(int(header[15:])).decode()})
        self.on_event({"type": "ended", "worker": worker, "error": f"code {p.wait()}"})

    def send(self, worker, text):
        data = text.encode()
        try:
            self.running[worker].stdin.write(b"Content-Length: %d\r\n\r\n" % len(data) + data)
            self.running[worker].stdin.flush()
        except OSError:
            pass

    def stop(self, worker):
        self.running[worker].kill()

    def keep_only(self, bundles):
        pass


class Session:
    """One document of a worker, for tests without a browser"""
    next_worker = 1

    def __init__(self, engine, events, index, unit, uri, options=()):
        self.engine, self.events, self.uri = engine, events, uri
        self.worker = Session.next_worker
        Session.next_worker += 1
        self.next_id, self.version, self.progress = 1, 0, []
        self.diagnostics = {}
        sizes = {b["file"]: f"{b['file']} {b['sha256']} {b['unpacked']}" for b in index["bundles"]}
        engine.start(self.worker, [sizes[b] for b in unit["bundles"]], unit["leanPath"],
                     [f"{k}={json.dumps(v) if not isinstance(v, str) else v}" for k, v in unit.get("options", {}).items()],
                     unit.get("dir", "console"))
        self.wait(lambda e: e["type"] == "ready", 900)
        self.notify("initialize", {"processId": None, "rootUri": None, "capabilities": {}}, id=0)

    def event(self, timeout):
        """The next event of this worker"""
        end = time.monotonic() + timeout
        while True:
            e = self.events.get(timeout=max(0.01, end - time.monotonic()))
            if e["type"] == "log":
                print("   [engine]", e["text"].rstrip()[:600], flush=True)
            elif e["worker"] == self.worker:
                if e["type"] == "message":
                    e["json"] = m = json.loads(e["text"])
                    if m.get("method") == "textDocument/publishDiagnostics":
                        self.diagnostics[m["params"].get("version")] = m["params"]["diagnostics"]
                elif e["type"] == "install":
                    self.progress.append(e)
                return e

    def wait(self, wanted, timeout=300):
        end = time.monotonic() + timeout
        while True:
            try:
                e = self.event(max(0.01, end - time.monotonic()))
            except queue.Empty:
                raise TimeoutError(f"worker {self.worker}: nothing for {timeout} s") from None
            if wanted(e):
                return e
            if e["type"] == "ended":
                raise RuntimeError(f"worker {self.worker} ended: {e['error'] or '(stopped)'}")

    def notify(self, method, params, **more):
        self.engine.send(self.worker, json.dumps({"jsonrpc": "2.0", "method": method, "params": params, **more}))

    def request(self, method, params, timeout=300):
        number, self.next_id = self.next_id, self.next_id + 1
        self.notify(method, params, id=number)
        m = self.wait(lambda e: e["type"] == "message" and e["json"].get("id") == number and "method" not in e["json"], timeout)["json"]
        if "error" in m:
            raise RuntimeError(f"{method}: {m['error']}")
        return m["result"]

    def write(self, text):
        """Opens the document with `text`, or changes it"""
        self.version += 1
        self.text = text
        if self.version == 1:
            self.notify("textDocument/didOpen", {"textDocument": {
                "uri": self.uri, "languageId": "lean4", "version": 1, "text": text}, "dependencyBuildMode": "never"})
        else:
            self.notify("textDocument/didChange", {"textDocument": {"uri": self.uri, "version": self.version},
                                                   "contentChanges": [{"text": text}]})

    def check(self, text, timeout=300):
        """The diagnostics of `text`"""
        self.write(text)
        self.request("textDocument/waitForDiagnostics", {"uri": self.uri, "version": self.version}, timeout)
        return self.diagnostics.get(self.version, [])

    def call(self, method, params, line, timeout=300):
        session = self.request("$/lean/rpc/connect", {"uri": self.uri}, timeout)["sessionId"]
        return self.request("$/lean/rpc/call", {
            "textDocument": {"uri": self.uri}, "position": {"line": line, "character": 0},
            "sessionId": session, "method": method, "params": params}, timeout)

    def stop(self, timeout=60, cancel=True):
        """As ios/pages/native-worker.mjs: with `cancel` the document's change cancels the work first"""
        start = time.monotonic()
        if cancel and self.version:
            imports = [i for i, line in enumerate(self.text.split("\n")) if line.startswith("import ")]
            self.write("\n".join(self.text.split("\n")[:max(imports, default=-1) + 1]) + "\n")
        self.engine.stop(self.worker)
        self.wait(lambda e: e["type"] == "ended", timeout)
        return time.monotonic() - start
