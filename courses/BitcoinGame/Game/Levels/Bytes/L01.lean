import Game.Doc.Wire

World "Bytes"
Level 1

Title "Low byte first"

Introduction "A field contains 500 units. Since `500 = 244 + 256`, its two bytes are 244 and 1, in that order. Check this with `rfl`."

open Bitcoin

Statement : little 2 500 = [244, 1] := by
  Hint "The low byte comes first. Both sides compute to the same list."
  rfl

NewTactic rfl

NewDefinition Bitcoin.little
