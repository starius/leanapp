import Game.Metadata

open GT

World "Trees"
Level 5
Title "An empty threat"

Introduction "The incumbent gets `3` if entry never occurs. Check that staying out and threatening a fight is Nash in complete plans, even though fighting is worse when entry actually occurs."

Statement : pureNash entry false true ∧ (entry true true).2 < (entry true false).2 := by
  Hint "The incumbent cannot change the outcome by changing its plan while the entrant stays out. Unfold both best-response tests and evaluate."
  unfold pureNash rowBest colBest
  decide
