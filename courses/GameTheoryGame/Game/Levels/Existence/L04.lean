import Game.Metadata

open GT

World "Existence"
Level 4
Title "A mixed deviation cannot help"

Introduction "Suppose the two pure returns are both bounded by the current payoff. Extend this comparison to any real mixture of the two actions."

/-- Any mixture of two payoffs bounded by the same value is also bounded by that value. -/
TheoremDoc mixed_bound as "mixed_bound" in "Nash"

Statement mixed_bound (a x y v : ℝ) (ha : 0 ≤ a ∧ a ≤ 1) (hx : x ≤ v) (hy : y ≤ v) : blend a x y ≤ v := by
  Hint "Multiply the payoff gaps by `a` and `1-a` as in the rational case. Add the two nonnegative products."
  unfold blend
  have h₁ := mul_nonneg ha.1 (sub_nonneg.mpr hx)
  have h₂ := mul_nonneg (sub_nonneg.mpr ha.2) (sub_nonneg.mpr hy)
  linarith
