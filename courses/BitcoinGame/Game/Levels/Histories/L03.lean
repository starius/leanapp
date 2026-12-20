import Game.Doc.Chain

World "Histories"
Level 3

Title "Credit for a header"

Introduction "For a valid target, the work increment is the integer quotient of `2^256` by the target plus one. Compute it for 65,535."

open Bitcoin

Statement : blockWork 65535 = 2^240 := by
  Hint "The denominator is `2^16`."
  decide
