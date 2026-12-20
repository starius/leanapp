import Game.Doc.Blocks

World "Commitments"
Level 2

Title "Coinbase first"

Introduction "A coinbase has one input naming a null outpoint. Show that even two well-positioned-looking coinbase transactions cannot both occur in the same block."

open Bitcoin

Statement : positioned [rewardTx, payment] = true ∧ positioned [rewardTx, rewardTx] = false := by
  Hint "Inspect the inputs of every transaction after the first."
  decide

NewDefinition Bitcoin.positioned
