import Game.Doc.Blocks

World "Connection"
Level 2

Title "A failing suffix"

Introduction "Try to spend the original coin twice. Even though the first update succeeds, the whole block must be rejected."

open Bitcoin

Statement : feesOf [firstSpend, firstSpend] = none := by
  Hint "The second lookup fails. Neither a fee total nor an updated view is returned."
  decide +kernel
