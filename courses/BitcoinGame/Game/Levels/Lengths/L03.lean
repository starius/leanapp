import Game.Doc.Wire

World "Lengths"
Level 3

Title "Too many bytes"

Introduction "The two-byte payload says 252. Why would accepting it give two names to one count? Verify rejection."

open Bitcoin

Statement : readCount [253, 252, 0] = none := by
  Hint "A payload after marker 253 must be at least 253."
  rfl

NewDefinition Bitcoin.readCount
