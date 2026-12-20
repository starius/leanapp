import Game.Metadata

open GT

World "Auctions"
Level 3
Title "The cost of overbidding"

Introduction "If the rival bid exceeds your value, a deviation that wins makes you strictly worse off."

Statement (v b r : ℤ) (dear : v < r) (win : r ≤ b) : bidGain v b r < bidGain v v r := by
  Hint "Resolve the two allocation tests using `win` and `not_le_of_gt dear`."
  simp [bidGain, win, not_le_of_gt dear] <;> omega
