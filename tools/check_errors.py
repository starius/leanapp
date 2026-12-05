#!/usr/bin/env python3
"""Check the cases of lost_errors.json of a game: commands whose error Lean v4.36 lost while the
game's tactic had the syntax of a built-in one, or that a game feared would lose it (an error in
`have`'s proof, Number Theory). The last command must report the error, no
command the warning "declaration uses `sorry`", and the level must not be completed. Run like
diff_check.py, on one built variant of the game (run_gates.py runs it on the installed one).

  check_errors.py --game DIR --game-id OWNER/REPO --lean LEAN --lean-path P [--arg -Dx=y ...]
"""
import argparse, json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_level import run_check  # noqa: E402
from diff_check import level_inventory, level_meta  # noqa: E402

CASES = Path(__file__).resolve().parent / "lost_errors.json"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--game", required=True)
    ap.add_argument("--game-id", required=True)
    ap.add_argument("--lean", required=True)
    ap.add_argument("--lean-path", required=True)
    ap.add_argument("--arg", action="append", default=[])
    a = ap.parse_args()
    game = Path(a.game)
    failed = 0
    for c in json.loads(CASES.read_text())["cases"]:
        if c["game"] != a.game_id.lower():
            continue
        inv = level_inventory(level_meta(game, c["world"], c["level"]))
        res, _, _ = run_check(game, c["world"], c["level"], c["commands"], mode="lean", lean=a.lean,
                              lean_path=a.lean_path, src_path=str(game), cwd=str(game), args=a.arg,
                              inventory=inv)
        steps = res.get("steps") or []
        diags = [(d.get("severity"), d.get("message", "")) for s in steps for d in s.get("diagnostics", [])]
        last = [(d.get("severity"), d.get("message", "")) for d in (steps[-1].get("diagnostics", []) if steps else [])]
        ok = (any(sev == 1 and c["error"] in msg for sev, msg in last)
              and not any("declaration uses `sorry`" in msg for _, msg in diags)
              and res.get("completed") is False)
        print(("ok  " if ok else "FAIL"), c["world"], c["level"], c["commands"][-1], "->", last)
        failed += not ok
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
