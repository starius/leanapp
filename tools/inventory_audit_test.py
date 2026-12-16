#!/usr/bin/env python3
"""Tests inventory_audit.py's reading of a level: which names a proof or a text's code uses (a
name in a binder is the level's own, and so is a later use of it; an earlier use is not), and
which hints count (commented-out ones do not). Exits 1 on a failure."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from inventory_audit import HINT, names, uncommented  # noqa: E402

KEYWORDS = {"intro", "exact", "have", "cases", "obtain", "fun", "assumption", "specialize", "rw", "at"}
CASES = [
    ("intro h; exact not_false", {"not_false"}),
    ("exact not_false\nintro not_false", {"not_false"}),
    ("have all := knight_said stB h\ncases all ; assumption", {"knight_said", "stB", "h"}),
    ("obtain ⟨a, b⟩ := foo\nexact a", {"foo"}),
    ("fun x => bar x", {"bar"}),
    ("specialize hS (Set.union_subset hs ht)", {"hS", "Set.union_subset", "hs", "ht"}),
    ("rw [iff_iff_and_or_not_and_not.symm] at stR", {"iff_iff_and_or_not_and_not.symm", "stR"}),
    ("have h₁ := mul_left_cancel₀ hx h'", {"mul_left_cancel₀", "hx", "h'"}),
]
HINTS = '''  Hint "shown `a`"
  -- Hint "commented `b`"
  /-
  Hint "in a block comment `c`"
  -/
  Hint (hidden := true) (strict := true) "hidden `d`"
'''

failed = 0
for text, want in CASES:
    got = names(text) - KEYWORDS
    if got != want:
        failed += 1
        print(f"FAIL {text!r}: {sorted(got)}, expected {sorted(want)}")
hints = HINT.findall(uncommented(HINTS))
if hints != ["shown `a`", "hidden `d`"]:
    failed += 1
    print(f"FAIL hints: {hints}")
print(f"{len(CASES) + 1 - failed} of {len(CASES) + 1} passed")
sys.exit(1 if failed else 0)
