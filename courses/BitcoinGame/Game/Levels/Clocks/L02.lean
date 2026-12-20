import Game.Doc.Blocks

World "Clocks"
Level 2

Title "The parent clock"

Introduction "After BIP113 a time lock compares against the median of up to eleven previous timestamps. At equality, only the all-final sequence override helps here."

open Bitcoin

Statement : finalAt 700000 600000000 600000000 [1] = false ∧ finalAt 700000 600000000 600000000 [0xffffffff] = true := by
  Hint "The threshold is a timestamp. Compare the two sequence lists."
  decide
