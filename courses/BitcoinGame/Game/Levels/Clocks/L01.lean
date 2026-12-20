import Game.Doc.Blocks

World "Clocks"
Level 1

Title "Strictly past the height"

Introduction "A nonfinal input makes locktime 200 binding. Check the candidate at height 200 and the one immediately after it."

open Bitcoin

Statement : finalAt 200 0 200 [1] = false ∧ finalAt 201 0 200 [1] = true := by
  Hint "Absolute locktime must be strictly below the reference."
  decide

NewDefinition Bitcoin.finalAt
