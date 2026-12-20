import Game.Metadata

open GT

World "Auctions"
Level 4
Title "Truthful bidding is weakly dominant"

Introduction "Prove the comparison for every value, every rival bid and every alternative bid, including ties."

Statement (v b r : ℤ) : bidGain v b r ≤ bidGain v v r := by
  Hint "Split on `r ≤ b` and `r ≤ v`. Simplify the payments in each case and use integer arithmetic."
  by_cases hb : r ≤ b <;> by_cases hv : r ≤ v <;>
    simp [bidGain, hb, hv] <;> omega

Conclusion "Bidding your value never loses surplus relative to another bid. It need not be the unique best response to one fixed rival bid."
