import Game.Doc.Wire

World "Lengths"
Level 4

Title "Prefix or complete message?"

Introduction "The first byte can be a valid count even when the entire message is not one count. Prove both judgments."

open Bitcoin

Statement : readCount [2, 99] = some (2, [99]) ∧ wholeCount [2, 99] = none := by
  Hint "Split with `constructor`, then use `rfl` for each parser."
  constructor
  · rfl
  · rfl

NewTactic constructor

NewDefinition Bitcoin.wholeCount
