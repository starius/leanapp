#!/usr/bin/env python3
"""The imports that replace `import Mathlib.Tactic` (and LinAlg's `import Mathlib`) in game K:
every module outside the game and Init that defines a constant the game uses or names
(K-used.txt, used_modules.lean), every module behind a tactic of the game's inventory (K-tm.txt,
tactic_modules.lean), and for such a module Mathlib.Tactic.X.Y... its umbrella Mathlib.Tactic.X
when that is in Mathlib.Tactic's closure (so that extensible tactics such as norm_num keep their
extensions).
Fails if a tactic of the inventory has no tactic syntax and names no constant, or if a module
was not found ("?").
narrow_set.py DIR K TACTIC_CLOSURE"""
import sys
d, k, tc = sys.argv[1:4]
closure = set(open(tc).read().split())
need = {l.split()[0] for l in open(f"{d}/{k}-used.txt")}
tactic_mods = set()
unresolved = []
for l in open(f"{d}/{k}-tm.txt"):
    p = l.split()
    if p[0] in ("KIND", "ELAB", "MACRO"):
        tactic_mods.add(p[3])
    elif p[0] == "NOKIND":
        # a definition the inventory lists among its tactics: its module is needed like any other
        if len(p) > 2:
            need.add(p[2])
        else:
            unresolved.append(p[1])
if unresolved:
    sys.exit(f"{k}: inventory tactics with no tactic syntax and no constant: {' '.join(unresolved)}")
need |= tactic_mods
for m in tactic_mods:
    parts = m.split(".")
    if parts[:2] == ["Mathlib", "Tactic"] and len(parts) > 3 and ".".join(parts[:3]) in closure:
        need.add(".".join(parts[:3]))
if "?" in need | tactic_mods:
    sys.exit(f"{k}: a constant or tactic whose module was not found")
for m in sorted(need):
    if m in ("Mathlib", "Mathlib.Tactic") or m.split(".")[0] in ("Game", "Init"):
        continue
    print(m)
