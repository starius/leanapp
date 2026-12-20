import Game.Doc.Transactions

World "Coins"
Level 3

Title "Conservation"

Introduction "A transaction must have enough input value to pay for all its outputs. This matters when modeling amounts with `Nat`. Subtraction stops at zero, so `3 - 5 = 0`. A calculated fee of zero alone would hide that shortfall.

The hypothesis `cover : sent ≤ available` rules it out. Prove the conservation equation for every covered payment. It says that the value sent plus the fee accounts for the entire input.

Use `unfold name` when you want Lean to replace a defined function by its formula in the goal."

open Bitcoin

Statement (available sent : Nat) (cover : sent ≤ available) : sent + fee available sent = available := by
  Hint (strict := true) "First make the subtraction in the fee visible."
  Hint (strict := true) (hidden := true) "Open just the definition of `fee`. Leave the numbers as variables."
  Hint (strict := true) (hidden := true) "Enter `unfold fee`."
  unfold fee
  Hint (strict := true) "The goal now adds the amount sent back to the difference. The hypothesis ensures that no subtraction was cut off."
  Hint (strict := true) (hidden := true) "Use linear arithmetic on the goal and `cover`."
  Hint (strict := true) (hidden := true) "Enter `omega`."
  omega

NewTactic unfold
