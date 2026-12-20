import Game.Doc.Blocks

World "Connection"
Level 4

Title "Fees move value"

Introduction "A block can claim less than its allowance. Prove that if the coinbase claim is at most subsidy plus fees, the claim minus fees cannot exceed the subsidy."

open Bitcoin

Statement (claim fees h : Nat) (cap : claim ≤ subsidy h + fees) : claim - fees ≤ subsidy h := by
  Hint "The upper bound is already in the hypothesis. Use linear arithmetic."
  omega
