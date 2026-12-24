import GameApi
import Game.CompactHints
import GameServer.CheckProof.FindHints

/-!
Run with Lean 4.36.0, the packed Real Analysis game's LEAN_PATH and
GameServer 8d7bd73afb67c560c277570e3f513a4a354a00e4. From the repository root,
run `lean research/CompactHintsEquivalence.lean` after setting LEAN_PATH.
No game build or browser is needed once the packed modules are available.

The literal names and unused arguments below are deliberate. The ordinary
Statement and both scoped versions must produce the same matching behavior. In
particular, changing which of two shadowed names is used would break parity.
-/

open Lean Meta GameServer

set_option linter.unusedVariables false
Game "HintTest"
World "Equivalence"

Level 1
Statement (x pad y : Nat) : ∀ x : Nat, y = y := by
  Hint "Literal x, pad, y."
  Hint (hidden := true) (strict := true) "Use {y} and {x}, then {y}."
  intro x
  Hint (strict := true) (hidden := false) "Shadowed {x}."
  rfl

Level 2
open scoped RealAnalysisCompactHints in
Statement (x pad y : Nat) : ∀ x : Nat, y = y := by
  Hint "Literal x, pad, y."
  Hint (hidden := true) (strict := true) "Use {y} and {x}, then {y}."
  intro x
  Hint (strict := true) (hidden := false) "Shadowed {x}."
  rfl

Level 3
set_option realAnalysis.directInterpolation true in
set_option realAnalysis.sampleHintSequence true in
open scoped RealAnalysisCompactHints in
Statement (x pad y : Nat) : ∀ x : Nat, y = y := by
  Hint "Literal x, pad, y."
  Hint (hidden := true) (strict := true) "Use {y} and {x}, then {y}."
  intro x
  Hint (strict := true) (hidden := false) "Shadowed {x}."
  rfl

private def levelAt (i : Nat) : MetaM GameLevel := do
  let some lvl := (← getCurWorld).levels.get? i | throwError "missing test level {i}"
  return lvl

private def bindings : Expr → Nat
  | .lam _ _ body _ | .mdata _ body => bindings body
  | .letE _ _ _ body _ => 1 + bindings body
  | _ => 0

run_meta do
  let a := (← levelAt 1).hints
  let b := (← levelAt 2).hints
  let c := (← levelAt 3).hints
  unless a.size == 3 && b.size == 3 && c.size == 3 do throwError "missing hint"
  for group in [b, c] do
    for p in a, q in group do
      unless p.rawText == q.rawText && p.strict == q.strict && p.hidden == q.hidden &&
          p.goal.abstractMVarsResult.expr == q.goal.abstractMVarsResult.expr do
        throwError "changed hint or trigger at {p.rawText}"
  let before := a.map fun h => bindings h.text
  let after := b.map fun h => bindings h.text
  let direct := c.map fun h => bindings h.text
  unless before == #[4, 4, 5] && after == #[0, 2, 2] && direct == #[0, 0, 0] do
    throwError "unexpected interpolation bindings {before} → {after} → {direct}"
  logInfo m!"Interpolation bindings {before} → {after} → {direct}"

private def checkHints (goal : MVarId) (expected : Array (String × Bool)) : MetaM Unit := do
  let a ← findHints goal (← levelAt 1)
  let b ← findHints goal (← levelAt 2)
  let c ← findHints goal (← levelAt 3)
  for hints in [a, b, c] do
    let shown := hints.map fun h => (h.text, h.hidden)
    unless shown == expected do throwError "expected {repr expected}, got {repr shown}"
  for (group, recursiveName) in [(b, `level2), (c, `level3)] do
    for p in a, q in group do
      -- Only the synthetic recursive declaration differs between the levels.
      let names := p.varNames.map fun (x, y) => (if x == `level1 then recursiveName else x, y)
      unless p.rawText == q.rawText && names.size == q.varNames.size &&
          names.all (fun pair => q.varNames.contains pair) do
        throwError "changed translation data for {p.text}"

example (first filler last : Nat) : ∀ second : Nat, last = last := by
  run_tac do
    checkHints (← Lean.Elab.Tactic.getMainGoal)
      #[("Literal x, pad, y.", false), ("Use last and first, then last.", true)]
  intro second
  -- All paths use the first x when two declarations share that name.
  run_tac checkHints (← Lean.Elab.Tactic.getMainGoal) #[("Shadowed first.", false)]
  rfl

-- One extra premise should suppress both strict hints and preserve the loose one.
example (first filler last : Nat) : ∀ second : Nat, last = last := by
  have extra : True := by trivial
  run_tac checkHints (← Lean.Elab.Tactic.getMainGoal) #[("Literal x, pad, y.", false)]
  intro second
  run_tac checkHints (← Lean.Elab.Tactic.getMainGoal) #[]
  rfl

-- Opening the scope above must leave subsequent lessons unchanged.
Level 4
Statement (x : Nat) : x = x := by
  Hint "Literal x."
  rfl

run_meta do
  let h := (← getCurLevel).hints
  unless h.map (fun item => bindings item.text) == #[2] do
    throwError "compact elaboration escaped its scope"

-- Check the actual fallback signal used by Lean's tactic dispatcher.
open Lean.Elab in
private def expectFallback (seq : TSyntax ``Lean.Parser.Tactic.tacticSeq) :
    Tactic.TacticM Unit := do
  let body := seq.raw[0]
  unless body.isOfKind ``Lean.Parser.Tactic.tacticSeq1Indented do
    throwError "expected an indented tactic sequence"
  let declined ← catchInternalId unsupportedSyntaxExceptionId
    (do RealAnalysisCompactHints.elaborateSample body; pure false)
    (fun _ => pure true)
  unless declined do throwError "sample elaborator intercepted an unrelated sequence"

-- Leave ordinary learner commands alone, even in a level with the option on.
set_option realAnalysis.sampleHintSequence true in
open scoped RealAnalysisCompactHints in
example (x : Nat) : x = x ∧ x = x := by
  run_tac expectFallback (← `(Lean.Parser.Tactic.tacticSeq| constructor; rfl; rfl))
  constructor
  rfl
  rfl

-- Merely opening the scope cannot turn on the long sample's special path.
open scoped RealAnalysisCompactHints in
example : True := by
  run_tac expectFallback (← `(Lean.Parser.Tactic.tacticSeq| Hint "Test."; trivial))
  trivial

-- A sequence with actual hints must be accepted and run every command in order.
Level 5
set_option realAnalysis.sampleHintSequence true in
open scoped RealAnalysisCompactHints in
Statement (x : Nat) : x = x ∧ x = x := by
  run_tac do
    let seq ← `(Lean.Parser.Tactic.tacticSeq|
      Hint "First."
      constructor
      rfl
      Hint (hidden := true) "Second."
      rfl)
    RealAnalysisCompactHints.elaborateSample seq.raw[0]

run_meta do
  let h := (← getCurLevel).hints
  unless h.map (fun item => (item.rawText, item.hidden)) ==
      #[("First.", false), ("Second.", true)] do
    throwError "sample sequence changed hint order or visibility"
