import Game.Doc.Blocks

World "Connection"
Level 5

Title "Two resource limits"

Introduction "Each stripped byte contributes four units in total. Extra witness bytes contribute one. The mainnet limits are four million weight units and 80,000 signature-operation cost units. Test one exact boundary and one excess."

open Bitcoin

Statement : weight 900000 1300000 = 4000000 ∧ 80000 < sigCost 19000 1000 1 := by
  Hint "Legacy and P2SH counts each have a factor of four. Add the witness cost once."
  decide

NewDefinition Bitcoin.weight
