import Game.Doc.Blocks

World "Commitments"
Level 2

Title "Coinbase first"

Introduction "A coinbase creates the block’s reward without spending an ordinary earlier output. Its one special input names a **null outpoint**, a zero ID paired with the largest 32-bit index. The example `rewardTx` has this shape.

`positioned txs` requires a nonempty list with a coinbase first and no other coinbase. An ordinary payment may follow it. Checking the shape and position says nothing about how much the coinbase claims.

Compare `[rewardTx, payment]` with `[rewardTx, rewardTx]`. Both start correctly. Verify why only the first passes."

open Bitcoin

Statement : positioned [rewardTx, payment] = true ∧ positioned [rewardTx, rewardTx] = false := by
  Hint "Look at every entry after the first. Does any of them have the special single input?"
  Hint (hidden := true) "The two lists are fixed. Check both positions together using `decide`."
  Hint (hidden := true) "Enter `decide`."
  decide

NewDefinition Bitcoin.positioned Bitcoin.rewardTx
