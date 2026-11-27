#!/usr/bin/env python3
"""Self-test of diff_check.py's verdicts on a fake one-level game, with the proof check replaced
by a stub (no Lean needed): what passes, what fails and how it is reported.

  python3 tools/diff_check_test.py
"""
import contextlib, io, json, sys, tempfile, threading, unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import diff_check  # noqa: E402

LEVEL = """import Game.Metadata

World "W"
Level 1

Statement (n : Nat) : n = n := by
  Hint "Try `rfl`."
  rfl
"""


def make_game(root):
    gd = root / ".lake" / "gamedata"
    gd.mkdir(parents=True)
    (gd / "game.json").write_text(json.dumps({"name": "Test"}))
    (gd / "level__W__1.json").write_text(json.dumps({
        "module": "Game.L1", "statementName": "[anonymous]",
        "tactics": [{"name": "rfl"}], "theorems": [], "definitions": []}))
    (root / "Game").mkdir()
    (root / "Game" / "L1.lean").write_text(LEVEL)


def step(tactic, *messages):
    return {"tactic": tactic, "goals": [], "diagnostics": [
        {"line": 0, "character": 2, "severity": 1, "message": m} for m in messages]}


def good(steps):
    """What the stock server answers: the reference completes, probes get their message."""
    tactic = steps[0]
    msgs = []
    for thm in ("Nat.le_refl", "le_refl"):
        if tactic.endswith(f"@{thm}") or tactic.endswith(f"@_root_.{thm}"):
            msgs.append(f"The theorem/definition '{thm}' is not available in this game!")
    if tactic not in ("rfl",) and not msgs:
        msgs.append("unsolved goals")
    return {"steps": [step(""), step(tactic, *msgs)], "completed": not msgs}


class Stub:
    """run_check replacement: `behave(variant, steps, call)` -> result, or raises."""

    def __init__(self, behave):
        self.behave, self.calls, self.lock = behave, {}, threading.Lock()

    def __call__(self, game, world, level, steps, lean_path="", **kw):
        key = (lean_path, tuple(steps))
        with self.lock:
            n = self.calls[key] = self.calls.get(key, 0) + 1
        return self.behave(lean_path, steps, n), 0.0, 0.0


def run(behave):
    """(exit code, summary) of diff_check on the fake game with variants S (reference) and I."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp) / "game"
        make_game(root)
        out = Path(tmp) / "out.json"
        argv = ["diff_check.py", "--game", str(root), "--lean", "lean", "--variant", "stock=S",
                "--variant", "installed=I", "--jobs", "4", "--out", str(out)]
        with mock.patch.object(diff_check, "run_check", Stub(behave)), mock.patch.object(sys, "argv", argv), \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            try:
                diff_check.main()
                code = 0
            except SystemExit as e:
                code = e.code
        return code, json.loads(out.read_text())


class Verdicts(unittest.TestCase):
    def test_identical_passes(self):
        code, s = run(lambda v, steps, n: good(steps))
        self.assertEqual(code, 0)
        self.assertEqual((s["differences"], s["errors"], s["ref_failures"], s["probe_failures"]), ([], [], [], []))
        self.assertEqual(s["probes"]["thm-core"], {"exercised": 1})

    def test_diagnostic_order_is_not_a_difference(self):
        def behave(v, steps, n):
            res = good(steps)
            if steps == ["omega"]:
                res["steps"][1] = step("omega", "omega could not prove the goal",
                                       "The tactic 'omega' is not available in this game!")
                if v == "I":
                    res["steps"][1]["diagnostics"].reverse()
            return res
        code, s = run(behave)
        self.assertEqual((code, s["differences"]), (0, []))

    def test_missing_message_is_a_difference(self):
        def behave(v, steps, n):
            res = good(steps)
            if steps == ["omega"]:
                res["steps"][1] = step("omega", "omega could not prove the goal",
                                       *(["The tactic 'omega' is not available in this game!"] if v == "S" else []))
            return res
        code, s = run(behave)
        self.assertEqual(code, 1)
        self.assertEqual([(d["case"], d["rerun"]["reproduced"]) for d in s["differences"]], [("omega", True)])

    def test_difference_that_does_not_reproduce_still_fails(self):
        def behave(v, steps, n):
            res = good(steps)
            if steps == ["simp"] and v == "I" and n == 1:
                res["steps"][1]["diagnostics"] = []
            return res
        code, s = run(behave)
        self.assertEqual(code, 1)
        d, = s["differences"]
        self.assertEqual((d["case"], d["rerun"]["reproduced"], d["rerun"]["changed"]), ("simp", False, ["installed"]))

    def test_error_fails_even_if_the_rerun_errors_alike(self):
        def behave(v, steps, n):
            if steps == ["decide"] and (v == "I" or n > 1):
                raise RuntimeError("server crashed")
            return good(steps)
        code, s = run(behave)
        self.assertEqual(code, 1)
        self.assertEqual([(e["case"], e["variant"]) for e in s["errors"]], [("decide", "installed")])
        d, = s["differences"]
        self.assertEqual((d["rerun"]["reproduced"], sorted(d["rerun"]["errors"])), (False, ["installed", "stock"]))

    def test_reference_that_does_not_complete_fails(self):
        def behave(v, steps, n):
            res = good(steps)
            if steps == ["rfl"]:
                res["completed"] = False
            return res
        code, s = run(behave)
        self.assertEqual((code, s["ref_failures"], s["differences"]), (1, ["W/1"], []))

    def test_probe_without_its_message_fails(self):
        def behave(v, steps, n):
            res = good(steps)
            if steps == ["have := @Nat.le_refl"]:
                res["steps"][1] = step(steps[0], "unused variable")
            return res
        code, s = run(behave)
        self.assertEqual(code, 1)
        self.assertEqual(sorted(p["case"] for p in s["probe_failures"]), ["thm-core", "thm-core-d1"])


if __name__ == "__main__":
    unittest.main()
