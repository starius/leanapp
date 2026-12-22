import Game.Metadata

open GT

World "Existence"
Level 3
Title "The update stays in the interval"

Introduction "Abbreviate the first and second clipped gains (negative gains replaced by zero) by `a` and `b`. Both are nonnegative, by `ha` and `hb`. The assumptions `lo` and `hi` put the old probability `p` in the unit interval.

The new first weight is `p + a` and the other weight is `1 - p + b`. Their sum is `1 + a + b`. Prove that dividing the first weight by this total gives a number between zero and one. This is the part of the fixed-point argument that keeps each player inside the allowed strategy space."

Statement (p a b : ℝ) (lo : 0 ≤ p) (hi : p ≤ 1) (ha : 0 ≤ a) (hb : 0 ≤ b) :
    0 ≤ (p+a)/(1+a+b) ∧ (p+a)/(1+a+b) ≤ 1 := by
  Hint (strict := true) "What guarantees the total weight is strictly positive?"
  Hint (strict := true) (hidden := true) "Record the positive denominator first. Both gains are nonnegative and the original probabilities sum to one."
  Hint (strict := true) (hidden := true) "Try `have h : 0 < 1 + a + b := by linarith`."
  have h : 0 < 1 + a + b := by linarith
  Hint "A valid probability has a lower and an upper bound."
  Hint (hidden := true) "Prove nonnegativity first, then the bound by one."
  Hint (hidden := true) "Try `constructor`."
  constructor
  Hint "What signs do the numerator and denominator have?"
  Hint (hidden := true) "The rule `div_nonneg` reduces the lower bound to nonnegativity of both terms."
  Hint (hidden := true) "Try `apply div_nonneg`."
  apply div_nonneg
  Hint "The numerator adds a nonnegative gain to an existing probability."
  Hint (hidden := true) "Use `lo` and `ha` for the numerator."
  Hint (hidden := true) "Try `linarith`."
  linarith
  Hint "The total is even strictly positive."
  Hint (hidden := true) "The denominator bound follows from `{h}`."
  Hint (hidden := true) "Try `linarith`."
  linarith
  Hint "Dividing by a positive total gives at most one when the part does not exceed the total."
  Hint (hidden := true) "The equivalence `div_le_one {h}` uses positivity. Its reverse direction `.mpr` reduces the goal to a comparison without division."
  Hint (hidden := true) "Try `apply (div_le_one {h}).mpr`."
  apply (div_le_one h).mpr
  Hint "The difference between the total and the first weight is the other weight."
  Hint (hidden := true) "Use `p ≤ 1` and `0 ≤ b` to show the numerator is at most the denominator."
  Hint (hidden := true) "Try `linarith`."
  linarith

NewTheorem div_nonneg div_le_one
