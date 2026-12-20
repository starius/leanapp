import Game.Doc.Blocks

World "Connection"
Level 3

Title "Subsidy at a boundary"

Introduction "The **subsidy** is the maximum newly issued value allowed in a block, apart from fees. On Bitcoin mainnet it starts at 50 bitcoins, or 5,000,000,000 sats. Every 210,000 blocks it halves, rounding down to whole satoshis.

`subsidy height` uses the number of completed intervals. Height 209,999 is still in the first interval. Height 210,000 starts the next, with 25 bitcoins.

Compare the last block before the fourth halving with its first block. Divide each height by 210,000, ignoring the remainder, before checking the two amounts."

open Bitcoin

Statement : subsidy 839999 = 625000000 ∧ subsidy 840000 = 312500000 := by
  Hint "The heights 839,999 and 840,000 have three and four completed intervals respectively."
  Hint (hidden := true) "After three halvings the amount is 625,000,000 sats. Halve it once more and check both sides of the boundary together."
  Hint (hidden := true) "Enter `decide`."
  decide

NewDefinition Bitcoin.subsidy
