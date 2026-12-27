#!/usr/bin/env python3
"""Runs the app's engine (built for Linux) through many games in one process, as the app does.

  engine_test.py --lib liblean-offline.so --bundles DIR --content DIR --data DIR [--games A/B,...] [--levels N]

--bundles: the app's packed libraries with their index.json. --content: the same content unpacked
(nix build .#content), for the levels' files. --data: a folder for the app's data; what an earlier
run unpacked there is used again.
"""
import argparse
import json
import os
import queue
import re
import sys
import threading
import time
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools"), str(Path(__file__).parent)]
from diff_check import level_inventory, reference_solution  # noqa: E402
from engine import Engine, Session, StockLean  # noqa: E402

LOOP = "partial def spin (n : Nat) : Nat := spin (n + 1)\n#eval spin 0\n"
# in Lean's own compiled code, which only looks at the interruption checkpoints
SLOW = "set_option maxRecDepth 1000000 in\nset_option maxHeartbeats 0 in\nexample : (List.range 3000).foldl (· + ·) 0 = 1 := by decide\n"

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
for name in ("bundles", "content"):
    ap.add_argument("--" + name, type=Path, required=True)
for name in ("lib", "data"):
    ap.add_argument("--" + name, type=Path)
ap.add_argument("--stock", help="the program lean, to be used instead of --lib and --data")
ap.add_argument("--games", help="OWNER/REPO,... (default: all)")
ap.add_argument("--levels", type=int, default=1, help="how many levels of each game (default: 1)")
ap.add_argument("--rounds", type=int, default=1)
args = ap.parse_args()
index = json.loads((args.bundles / "index.json").read_text())
tree = args.content / "tree"
events = queue.Queue()
engine = StockLean(args.stock, tree, events.put) if args.stock else Engine(args.lib, args.bundles, args.data, events.put)
failures = []


class Peak(threading.Thread):
    """The most memory of its own (not the mapped files) that this process had"""

    def __init__(self):
        super().__init__(daemon=True)
        self.value = 0
        self.start()

    def run(self):
        while True:
            for line in open("/proc/self/status"):
                if line.startswith("RssAnon:"):
                    self.value = max(self.value, int(line.split()[1]) // 1024)
            time.sleep(0.02)

    def take(self):
        value, self.value = self.value, 0
        return value


peak = Peak()


def report(name, ok, detail=""):
    print(f"{'ok  ' if ok else 'FAIL'} {name} {detail}", flush=True)
    if not ok:
        failures.append(name)


def levels(game, count):
    data = json.loads((tree / game["dir"] / ".lake/gamedata/game.json").read_text())
    for world in (n for n in data["worlds"]["nodes"]):
        for level in range(1, data["worldSize"].get(world, 0) + 1):
            meta = json.loads((tree / game["dir"] / f".lake/gamedata/level__{world}__{level}.json").read_text())
            if meta["module"] == "[anonymous]":
                continue
            path = meta["module"].replace(".", "/") + ".lean"
            source = (tree / game["dir"] / path).read_text()
            proof = reference_solution(source, meta["statementName"])
            if proof:
                yield data["name"], world, level, path, source, meta, proof
                count -= 1
                if count == 0:
                    return


def check(session, name, world, level, source, meta, tactics):
    """What web/runtime/engine.mjs does for a proof"""
    header = (f"import GameServer\n{source}\n\nRunner {json.dumps(name)} {json.dumps(world)} {level} (difficulty := 2) "
              f"(inventory := {json.dumps(level_inventory(meta), ensure_ascii=False)}) := by\n")
    steps = [t.rstrip().split("\n") for t in tactics if t.strip()]
    session.check(header + "\n".join("  " + line for s in steps for line in s) + "\n")
    line = header.count("\n")
    return session.call("Game.checkProof", {
        "gameId": name, "worldId": world, "levelId": level, "proofStartLine": line,
        "stepLines": [len(s) for s in steps], "hovers": True}, line)


def play(game):
    session = None
    uris = {}  # levels with the same imports share a worker, as in web/runtime/engine.mjs
    title = f"{game['owner']}/{game['repo']}"
    try:
        for name, world, level, path, source, meta, proof in levels(game, args.levels):
            begun = time.monotonic()
            header = source[:max((m.end() for m in re.finditer(r"^import +\S+", source, re.M)), default=0)]
            uri = uris.setdefault(header, f"file:///content/{game['dir']}/{path}")
            if session is None or session.uri != uri:
                if session:
                    session.stop()
                session = Session(engine, events, index, game, uri)
            result = check(session, name, world, level, source, meta, proof)
            took = time.monotonic() - begun
            wrong = check(session, name, world, level, source, meta, ["exact this_is_no_proof"])
            done = result.get("completed") or result.get("completedWithWarnings")
            report(f"{title} {world} {level}", bool(done) and not wrong.get("completed"),
                   f"{took:.1f} s" if done else json.dumps([proof, [(s.get("tactic"), s.get("diagnostics")) for s in result.get("steps", [])]], ensure_ascii=False)[:3000])
        report(f"{title} stop", True, f"{session.stop():.2f} s, at most {peak.take()} MB")
    except (RuntimeError, TimeoutError, queue.Empty) as e:
        report(title, False, repr(e))
        if session:
            engine.stop(session.worker)


def console(header="import Mathlib.Analysis.SpecialFunctions.Pow.Real\nimport Mathlib.Tactic.Linarith"):
    return Session(engine, events, index, index["console"], "file:///content/console/Console.lean"), header + "\n"


def console_test():
    start = time.monotonic()
    session, header = console()
    found = session.check(header + "#eval (List.range 11).sum\nexample : (2 : ℝ) + 2 = 4 := by norm_num\n#eval 2 ^ 200\n#eval (10 : Int) / 0 + (-7) % 3\n")
    text = [d["message"] for d in found]
    report("console", text == ["55", str(2 ** 200), "2"], f"{time.monotonic() - start:.1f} s, at most {peak.take()} MB {text}")
    report("console: progress", all(a["done"] <= b["done"] for a, b in zip(session.progress, session.progress[1:])), str(len(session.progress)))
    for name, text in (("interpreter", LOOP), ("kernel", SLOW)):
        session.write(header + text)
        time.sleep(4)
        took = session.stop()
        report(f"stop during an endless computation ({name})", took < 20, f"{took:.1f} s")
        session, header = console()
        found = [d["message"] for d in session.check(header + "#eval 1 + 1\n")]
        report("console after it", found == ["2"], str(found))
    # as native-worker.mjs stops: the document's change cancels the work
    session.write(header + LOOP)
    time.sleep(2)
    session.write(header)
    took = session.stop()
    report("stop after a change of the document", took < 20, f"{took:.1f} s")
    # Lean ends its process when the imports change
    session, header = console("import Mathlib.Logic.Basic")
    session.check(header + "#eval 1\n")
    session.write("import Mathlib.Data.Nat.Basic\n#eval 1\n")
    try:
        session.wait(lambda e: False, 30)
    except (RuntimeError, TimeoutError) as e:
        report("change of the imports", "ended" in str(e), str(e))
    session, header = console("import Nowhere.At.All")
    found = [d["message"] for d in session.check(header)]
    report("unknown import", len(found) == 1 and "Nowhere" in found[0], str(found)[:300])
    session.stop()


def replace_test(game):
    """A newer start replaces the one that is being prepared"""
    sizes = {b["file"]: f"{b['file']} {b['sha256']} {b['unpacked']}" for b in index["bundles"]}
    for worker in (9001, 9002, 9003):
        engine.start(worker, [sizes[b] for b in game["bundles"]], game["leanPath"], [], game["dir"])
        time.sleep(0.3)
    engine.stop(9003)
    ended = set()
    while len(ended) < 3:
        e = events.get(timeout=60)
        if e["type"] == "ended":
            ended.add(e["worker"])
            report(f"replaced or stopped start {e['worker']}", not e["error"], e["error"])


wanted = args.games.lower().split(",") if args.games else None
games = [g for g in index["games"] if wanted is None or f"{g['owner']}/{g['repo']}".lower() in wanted]
begin = time.monotonic()
try:
    if not args.stock:
        replace_test(games[0])
    for _ in range(args.rounds):
        for g in games:
            play(g)
        if not args.stock:
            console_test()
except BaseException:
    traceback.print_exc()
    failures.append("exception")
print(f"{len(failures)} failures in {time.monotonic() - begin:.0f} s", failures)
sys.stdout.flush()
os._exit(1 if failures else 0)  # the engine's threads still run
