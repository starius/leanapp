import Game.Metadata

open GT

World "Auctions"
Level 2
Title "When the rival bid is affordable"

Introduction "Suppose the rival bid does not exceed your value. Show that any losing deviation is at best as good as bidding your value."

Statement (v b r : ℤ) (affordable : r ≤ v) (lose : b < r) : bidGain v b r ≤ bidGain v v r := by
  Hint "Use `simp [bidGain, affordable, not_le_of_gt lose]` and compare the surplus with zero."
  simp [bidGain, affordable, not_le_of_gt lose] <;> omega

NewTheorem not_le_of_gt
