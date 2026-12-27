#!/usr/bin/env python3
"""Lean ends by itself when the imports of its document change: each time the page must hear of it.

  exit_test.py --lib FILE --bundles DIR --data DIR [--rounds N]
"""
import argparse
import json
import os
import queue
import random
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from engine import Engine, Session  # noqa: E402

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
for name in ("lib", "bundles", "data"):
    ap.add_argument("--" + name, type=Path, required=True)
ap.add_argument("--rounds", type=int, default=50)
args = ap.parse_args()
index = json.loads((args.bundles / "index.json").read_text())
events = queue.Queue()
engine = Engine(args.lib, args.bundles, args.data, events.put)
rng = random.Random(0)
silent, slowest = 0, 0
for i in range(args.rounds):
    session = Session(engine, events, index, index["console"], "file:///console.lean")
    # with and without work that is still going on
    session.write("import Mathlib.Logic.Basic\n" + "".join(f"example : {n} + 0 = {n} := by simp\n" for n in range(rng.choice([1, 200]))))
    time.sleep(rng.random() * 3)
    session.write("import Mathlib.Data.Nat.Basic\n#eval 1\n")
    start = time.monotonic()
    try:
        session.wait(lambda e: False, 20)
    except TimeoutError:
        silent += 1
        session.stop()
    except RuntimeError as e:
        assert "code 2" in str(e), e
        slowest = max(slowest, time.monotonic() - start)
print(f"{args.rounds} rounds, silent in {silent}, else at most {slowest:.1f} s")
sys.stdout.flush()
os._exit(bool(silent))
