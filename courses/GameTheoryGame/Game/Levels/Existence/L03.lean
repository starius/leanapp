import Game.Metadata

open GT

World "Existence"
Level 3
Title "The update stays in the interval"

Introduction "Represent the two nonnegative clipped gains by `a` and `b`. Show that adding and normalizing cannot leave the probability interval."

Statement (p a b : ℝ) (lo : 0 ≤ p) (hi : p ≤ 1) (ha : 0 ≤ a) (hb : 0 ≤ b) :
    0 ≤ (p+a)/(1+a+b) ∧ (p+a)/(1+a+b) ≤ 1 := by
  Hint "Use `div_nonneg` for the lower bound. For the upper bound apply `(div_le_one h).mpr` with a proof `h` of a positive denominator."
  have h : 0 < 1 + a + b := by linarith
  constructor
  · apply div_nonneg <;> linarith
  · apply (div_le_one h).mpr
    linarith

NewTheorem div_nonneg div_le_one
