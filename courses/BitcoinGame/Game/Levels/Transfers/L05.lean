import Game.Doc.Transactions

World "Transfers"
Level 5

Title "Bound a single output"

Introduction "Output values are nonnegative. Derive the bound on the second output directly from the total."

open Bitcoin

Statement (a b : Nat) (h : a + b ≤ maxMoney) : b ≤ maxMoney := by
  Hint "Use `omega` to combine the inequality with nonnegativity."
  omega

NewTactic omega
