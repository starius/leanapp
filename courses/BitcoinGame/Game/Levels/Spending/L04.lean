import Game.Doc.Script

World "Spending"
Level 4

Title "A native version-one output"

Introduction "Taproot applies to a native 32-byte version-one program. A P2SH-wrapped program of this shape does not enter that path."

open Bitcoin

Statement : route true false 1 32 = .taproot ∧ route true true 1 32 = .future := by
  Hint "The second Boolean says whether the program was nested."
  decide
