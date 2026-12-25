#!/usr/bin/env python3
"""Check the excerpts that need Mathlib, hax or Aeneas. Not part of the normal build.

`import Std` does not provide their notation, so native.py only lists them.
`nix-build reading/external.nix` builds the libraries and runs this file. By
hand it needs Lean 4.36.0 and a LEAN_PATH that contains these builds:

- Mathlib fc4f59e577fe, as pinned in nix/sources.json
- https://github.com/cryspen/hax at 9eb0656b8b37579cc6e76070ea0fdae854ef0c84,
  directory hax-lib/proof-libs/lean (CoreModels)
- https://github.com/pereq-dev/aeneas at cfd79c8dfbf5c40cce1fb0bcf0cd0698ba648139,
  directory backends/lean, as required by that hax revision
"""
import argparse
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import course

LESSONS = {l['id']: l for c in course.CHAPTERS for l in c['lessons']}
AENEAS = 'import Aeneas\nimport CoreModels\nopen Aeneas.Std\n'
# What precedes an excerpt, and proofs of the answers and explanations around it.
CHECKS = {
    'finite-count': ('import Mathlib.Data.Finset.Card\nimport Mathlib.Data.Finset.Range\n'
                     'import Mathlib.Logic.Relation\nimport Mathlib.Data.List.Perm.Subperm\n' + LESSONS['relation']['code'], '''
example : ((Finset.range 7).filter fun n => n % 3 = 0).card = 3 := by decide
example : ([5, 5, 5].countP (· = 5) = 3) ∧ ({5, 5, 5} : Finset Nat).card = 1 := by decide
example (a b : Nat) (h : Step 2 a b) : Relation.ReflTransGen (Step 2) a b := .single h
example (a b c : Nat) (h : Relation.ReflTransGen (Step 2) a b) (s : Step 2 b c) :
    Relation.ReflTransGen (Step 2) a c := h.tail s
example : ¬ Relation.TransGen (fun _ _ : Nat => False) 0 0 := fun h => by cases h <;> assumption
-- list-order
example : [3, 2].Subperm [2, 3, 4] ∧ ¬ [2, 2].Subperm [2] := by decide
example (xs ys : List Nat) : xs.Subperm ys ↔ ∀ a, xs.count a ≤ ys.count a := List.subperm_iff_count'''),
    # This excerpt shows the imports itself.
    'imported-scalars': ('', '''
example : ℕ := (7#u8).val
example : ℤ := (2#i32).val
example : BitVec 8 := (200#u8).bv
example : (0x2a#u32).val = 42 := by decide
example : ((4#u64).val : ℤ) + (2#i32).val = 6 := by decide
example : (-1)#i8.val = -1 ∧ (-1)#i8.bv.toNat = 255 := by decide
example (x : I8) (h : 0 ≤ x.val) : (x.bv.toNat < 100 ↔ x.val < 100) := by
  have : x.val = x.bv.toInt := rfl
  have := x.bv.toInt_eq_toNat_cond; have := x.bv.isLt; simp at *; omega
example (x : I8) (h : x.val < 0) : ¬ x.bv.toNat < 100 := by
  have : x.val = x.bv.toInt := rfl
  have := x.bv.toInt_eq_toNat_cond; have := x.bv.isLt; simp at *; omega'''),
    'imported-results': (AENEAS, '''
example (a : Aeneas.Std.Array U8 6#usize) : List U8 := a.val
example (a : Aeneas.Std.Array U8 6#usize) : a.val.length = 6 := a.property
example (a : Slice U8) : List U8 := a.val
example (x : U32) : x.val ≤ U32.max := by scalar_tac
theorem largest : U32.max = 4294967295 := by simp [U32.max, U32.numBits]
example : RustM (CoreModels.core.option.Option U8) := .ok .None
example : (CoreModels.core.option.Option.Some 3 : Option Nat) = some 3 := rfl
example (x y : U32) (h : x.val + y.val = 5000000000) : ∀ z, x + y ≠ RustM.ok z := by
  intro z e
  have s := UScalar.add_equiv x y
  rw [e] at s
  have := s.1; simp at this; omega
example (x y : U32) (h : x.val + y.val = 300) : ∃ z, x + y = RustM.ok z := by
  have s := @U32.add_spec x y
  simp only [Aeneas.Std.WP.partialSpec] at s
  split at s <;> simp_all [largest]
  split at s <;> simp_all
example (x y z : U32) (h : x + y = RustM.ok z) : z.val = x.val + y.val := by
  have e := UScalar.add_equiv x y
  rw [h] at e
  exact e.2.1
example (s : U32) : RustM (Aeneas.Std.ControlFlow U32 Bool) := .ok (.cont s)
example (r : Bool) : RustM (Aeneas.Std.ControlFlow U32 Bool) := .ok (.done r)'''),
}


def source(key):
    before, after = CHECKS[key]
    return before + '\n\n-- ' + key + '\n' + course.EXTERNAL[key] + '\n' + after + '\n'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('lessons', nargs='*', default=sorted(CHECKS), help='lesson ids (default: all)')
    parser.add_argument('--lean', default='lean')
    parser.add_argument('--out', type=Path, required=True, help='folder for the generated Lean files')
    args = parser.parse_args()
    assert CHECKS.keys() == course.EXTERNAL.keys()
    args.out.mkdir(parents=True, exist_ok=True)
    for key in args.lessons:
        path = args.out / (key.replace('-', '_') + '.lean')
        path.write_text(source(key), encoding='utf-8')
        print('==', key, flush=True)
        subprocess.run([args.lean, '-DwarningAsError=true', str(path)], check=True)
