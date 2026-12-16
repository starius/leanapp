#!/usr/bin/env python3
"""Tests of content/short_names.lean and pack_game.apply_short_names.

  short_names_test.py [--lean LEAN --lean-path P1:P2]

Without --lean only the JSON part runs. With it, a Lean document made of `import GameServer`,
short_names.lean and the cases below is checked; LEAN_PATH must reach GameServer (e.g. a game
installed by install_emulate.py)."""
import argparse, json, os, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "content"))
import pack_game  # noqa: E402

CASES = r'''
namespace A
theorem foo : True := trivial
theorem onlyA : True := trivial
theorem nested.deep : True := trivial
end A
namespace B
theorem foo : True := trivial
theorem onlyB : True := trivial
end B
private theorem onlyB : True := trivial
theorem rootOnly : True := trivial
namespace C
theorem rootOnly : True := trivial
end C
namespace D
theorem exported : True := trivial
end D
export D (exported)

open A B C in
#eval show CommandElabM Unit from do
  let env ← getEnv
  let scope ← getScope
  let m := env.mainModule
  let check (full : Name) (bound : Array Name) (want : Option Name) : CommandElabM Unit := do
    let got := ShortNames.shortName env m scope full bound
    unless got == want do throwError "{full} {bound}: got {got}, want {want}"
  -- unique in an open namespace
  check `A.onlyA #[] (some `onlyA)
  -- the same last component in two open namespaces: keeps its namespace
  check `A.foo #[] (some `A.foo)
  check `B.foo #[] (some `B.foo)
  -- a private declaration of the level's module with the same name: ambiguous
  check `B.onlyB #[] (some `B.onlyB)
  -- a root declaration and one in an open namespace: ambiguous both ways, the root one has no
  -- longer name (the client then inserts the full name, as before)
  check `rootOnly #[] none
  check `C.rootOnly #[] (some `C.rootOnly)
  -- a hypothesis of the same name shadows it; so does one named like the namespace
  check `A.onlyA #[`onlyA] (some `A.onlyA)
  check `A.onlyA #[`onlyA, `A] none
  -- a name reached through an alias (`export`): an export after the level could make it win
  -- here and be missing there, so the full name
  check `D.exported #[] (some `D.exported)
  -- nested: the shortest suffix that resolves
  check `A.nested.deep #[] (some `nested.deep)
  -- the names of the statement and the variables
  let stx : TSyntax `Lean.Parser.Term.bracketedBinder :=
    ⟨Syntax.node .none `binder #[mkIdent `h, mkIdent `True]⟩
  let vars := ShortNames.boundNames .missing { scope with varDecls := #[stx] }
  unless vars.contains `h do throwError "variable names: {vars}"
  logInfo "short names: all cases pass"
'''


def test_json():
    with tempfile.TemporaryDirectory() as tmp:
        gd = Path(tmp)
        (gd / "level__W__1.json").write_text(json.dumps({"theorems": [
            {"name": "N.a", "displayName": "a"}, {"name": "N.b", "insert": "own"},
            {"name": "N.c"}]}))
        n = pack_game.apply_short_names(gd, {"W": {"1": {"N.a": "a", "N.b": "b"}}})
        data = json.loads((gd / "level__W__1.json").read_text())
        assert n == 1, n
        assert [t.get("insert") for t in data["theorems"]] == ["a", "own", None], data
    print("json: ok")


def test_lean(lean, lean_path):
    text = "import GameServer\n" + (ROOT / "content" / "short_names.lean").read_text() + CASES
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / "ShortNamesTest.lean"
        f.write_text(text)
        env = dict(os.environ, LEAN_PATH=lean_path)
        env.pop("SHORT_NAMES_OUT", None)
        r = subprocess.run([lean, str(f)], env=env, capture_output=True, text=True)
    out = r.stdout + r.stderr
    if r.returncode != 0 or "all cases pass" not in out or "error" in out:
        sys.exit("lean: FAILED\n" + out)
    print("lean: ok")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lean")
    ap.add_argument("--lean-path", default="")
    a = ap.parse_args()
    test_json()
    if a.lean:
        test_lean(a.lean, a.lean_path)


if __name__ == "__main__":
    main()
