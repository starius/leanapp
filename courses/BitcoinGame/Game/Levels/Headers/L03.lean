import Game.Doc.Chain

World "Headers"
Level 3

Title "The boundary counts"

Introduction "A target comparison is inclusive. For a supplied target of 65,536, compare a digest equal to it with the next integer."

open Bitcoin

Statement : meetsTarget 0x03010000 65536 = true ∧ meetsTarget 0x03010000 65537 = false := by
  Hint "The exponent is three, so the coefficient needs no shift."
  decide
