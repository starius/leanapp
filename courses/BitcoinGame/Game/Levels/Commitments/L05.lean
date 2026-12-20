import Game.Doc.Blocks

World "Commitments"
Level 5

Title "A separate witness root"

Introduction "The witness tree uses zero for its coinbase leaf. When a commitment is present, the coinbase witness must hold exactly one 32-byte reserved value. Even a matching digest cannot replace that value."

open Bitcoin

Statement : witnessGate true true (some true) [] = false ∧ witnessGate true true none [] = false := by
  Hint "In the second case, witness data is present but the commitment is absent."
  decide
