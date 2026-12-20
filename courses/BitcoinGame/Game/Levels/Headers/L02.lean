import Game.Doc.Chain

World "Headers"
Level 2

Title "Invalid targets"

Introduction "The target must be positive and no greater than the mainnet limit. Check zero, a set sign bit and a magnitude beyond the limit."

open Bitcoin

Statement : target 0 = none ∧ target 0x03810000 = none ∧ target 0x1e00ffff = none := by
  Hint "Check each compact value using `decide`."
  decide
