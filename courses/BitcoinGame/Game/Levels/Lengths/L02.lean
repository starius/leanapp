import Game.Doc.Wire

World "Lengths"
Level 2

Title "The first marker"

Introduction "The count 253 needs both a marker and a two-byte payload. Verify its canonical form."

open Bitcoin

Statement : compact 253 = [253, 253, 0] := by
  Hint "The second 253 contributes to the value. The first gives the width."
  rfl
