import Game.Metadata

open GT

World "Mixing"
Level 3
Title "All mixtures, including the edges"

Introduction "Suppose each pure deviation earns at most `v`. Prove that every mixture of the two actions also earns at most `v`. This includes probabilities zero and one."

Statement (p x y v : ℚ) (hp : prob p) (hx : x ≤ v) (hy : y ≤ v) : lottery p x y ≤ v := by
  Hint "Multiply the two nonnegative payoff gaps by their weights. Use `mul_nonneg` and `sub_nonneg.mpr`, then combine the inequalities with `linarith`."
  unfold lottery
  have h₁ := mul_nonneg hp.1 (sub_nonneg.mpr hx)
  have h₂ := mul_nonneg (sub_nonneg.mpr hp.2) (sub_nonneg.mpr hy)
  linarith

NewTactic «have»
NewTheorem mul_nonneg sub_nonneg
