import Game.Metadata

open GT

World "Bargaining"
Level 2
Title "The credible outcome"

Introduction "Determine exactly which plans survive the root comparison and the continuation comparison."

Statement (e f : Bool) : entrySPE e f ↔ e = true ∧ f = false := by
  Hint "Unfold the subgame and best-response tests, then examine all four plans."
  unfold entrySPE pureNash rowBest colBest
  cases e <;> cases f <;> decide
