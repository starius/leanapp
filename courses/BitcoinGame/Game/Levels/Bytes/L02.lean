import Game.Doc.Wire

World "Bytes"
Level 2

Title "A byte left over"

Introduction "A parser reads exactly two bytes here. The third byte belongs to the next field. Predict the number and the remaining list."

open Bitcoin

Statement : readLE 2 [1, 2, 99] = some (513, [99]) := by
  Hint "The number is `1 + 2 * 256`. Check the pair with `rfl`."
  rfl

NewDefinition Bitcoin.readLE
