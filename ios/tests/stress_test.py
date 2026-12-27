#!/usr/bin/env python3
"""Starts and stops the app's engine at random moments, to find races between its threads.

  stress_test.py --lib FILE --bundles DIR --content DIR --data DIR [--rounds N] [--seed N] [--game A/B]
"""
import argparse
import json
import os
import queue
import random
import sys
import time
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from engine import Engine, Session  # noqa: E402

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
for name in ("lib", "bundles", "content", "data"):
    ap.add_argument("--" + name, type=Path, required=True)
ap.add_argument("--game", default="leanprover-community/nng4")
ap.add_argument("--rounds", type=int, default=1000)
ap.add_argument("--seed", type=int, default=0)
args = ap.parse_args()
index = json.loads((args.bundles / "index.json").read_text())
events = queue.Queue()
engine = Engine(args.lib, args.bundles, args.data, events.put)
game = next(g for g in index["games"] if f"{g['owner']}/{g['repo']}".lower() == args.game)
folder = args.content / "tree" / game["dir"]
file = sorted(folder.glob(".lake/gamedata/level__*__1.json"))[0]
level, world = json.loads(file.read_text()), file.name.split("__")[1]
source = (folder / (level["module"].replace(".", "/") + ".lean")).read_text()
name = json.loads((folder / ".lake/gamedata/game.json").read_text())["name"]
text = (f"import GameServer\n{source}\n\nRunner {json.dumps(name)} {json.dumps(world)} 1 "
        "(difficulty := 2) (inventory := []) := by\n  ")
rng = random.Random(args.seed)
print("seed", args.seed, "process", os.getpid(), flush=True)
begin = time.monotonic()
status = 0
try:
    for i in range(args.rounds):
        session = Session(engine, events, index, game, "file:///content/x.lean")
        kind = rng.randrange(4)
        if kind:
            session.write(text + "rfl\n")
        if kind == 2:  # further changes while it works
            for _ in range(rng.randrange(1, 6)):
                time.sleep(rng.random() / 10)
                session.write(text + rng.choice(["rfl", "simp", "skip", "exact foo", "sorry"]) + "\n")
        if kind == 3:
            session.check(text + "rfl\n")
        time.sleep(rng.random() * rng.choice([0, 0.02, 1]))
        took = session.stop()
        if took > 5 or i % 25 == 0:
            print(f"{i}: {kind}, stopped in {took:.2f} s, {time.monotonic() - begin:.0f} s in all", flush=True)
except BaseException:
    traceback.print_exc()
    status = 1
print("end", flush=True)
os._exit(status)
