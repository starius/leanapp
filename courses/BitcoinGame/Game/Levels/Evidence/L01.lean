import Game.Doc.Chain

World "Evidence"
Level 1

Title "Two reference cases"

Introduction "Two published Script tests use `DUP IF ENDIF`. One starts with a true item and one with a false item. Compare both verdicts against the recorded expectations."

open Bitcoin

Statement : legacyPair [81] [118,99,104] = true ∧ legacyPair [0] [118,99,104] = false := by
  Hint "The duplicate is consumed by the conditional. The original determines the final truth value."
  decide +kernel
