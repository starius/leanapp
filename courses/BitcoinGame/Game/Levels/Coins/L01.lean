import Game.Doc.Transactions

World "Coins"
Level 1

Title "The hundredth block"

Introduction "A **block** groups transactions. Its **height** counts blocks from the first one at height 0. Each block begins with a special transaction called the **coinbase** that can collect the block reward. A coinbase output must wait 100 blocks before it can be spent.

Our coin `original` comes from a coinbase at height 100. The test `mature coin height` checks just this waiting rule at the proposed spending height. Ordinary outputs pass this particular check immediately.

A coinbase born at height 7 first passes at 107. Find the corresponding boundary for our coin and verify both sides of it."

open Bitcoin

Statement : mature original 199 = false ∧ mature original 200 = true := by
  Hint (strict := true) "Subtract the creation height from each proposed height. The first difference is 99."
  Hint (strict := true) (hidden := true) "Check the two results separately with the conjunction tactic."
  Hint (strict := true) (hidden := true) "Enter `constructor`."
  constructor
  Hint (strict := true) "At height 199 the coin is one block short."
  Hint (strict := true) (hidden := true) "Reduce the comparison of 199 with the required height 200."
  Hint (strict := true) (hidden := true) "Enter `rfl`."
  rfl
  Hint (strict := true) "The age at height 200 is exactly 100 blocks. The rule permits equality."
  Hint (strict := true) (hidden := true) "Evaluate the same check at the first permitted height."
  Hint (strict := true) (hidden := true) "Enter `rfl`."
  rfl

NewDefinition Bitcoin.mature Bitcoin.original Bitcoin.Coin
