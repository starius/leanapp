import Game.Doc.Blocks

World "Connection"
Level 3

Title "Subsidy at a boundary"

Introduction "Compare the final block before the fourth halving with the first block after it. The reward rule uses whole satoshis."

open Bitcoin

Statement : subsidy 839999 = 625000000 ∧ subsidy 840000 = 312500000 := by
  Hint "Divide the height by the interval of 210,000 blocks."
  decide

NewDefinition Bitcoin.subsidy
