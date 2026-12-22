import Game.Metadata

open GT

World "Mixing"
Level 3
Title "All mixtures, including the edges"

Introduction "Suppose a fixed opponent gives your two pure actions payoffs `x` and `y`, both at most `v`. Could mixing them somehow beat `v`? Prove that `lottery p x y ≤ v` whenever `hp : prob p`, including `p = 0` and `p = 1`.

Look at the shortfalls `v - x` and `v - y`. They are nonnegative by `hx` and `hy`. Multiplying each by its nonnegative probability and adding gives the shortfall of the whole mixture.

Some tools for this proof: since `prob p` means `0 ≤ p ∧ p ≤ 1`, `hp.1 : 0 ≤ p` and `hp.2 : p ≤ 1`. The fact `sub_nonneg` is an equivalence `0 ≤ a - b ↔ b ≤ a`, and `.mpr` uses it from right to left, so `sub_nonneg.mpr hx : 0 ≤ v - x`. Finally `mul_nonneg h k` turns `0 ≤ s` and `0 ≤ t` into `0 ≤ s * t`. The tactic `have name := proof` stores such a fact for later."

Statement (p x y v : ℚ) (hp : prob p) (hx : x ≤ v) (hy : y ≤ v) : lottery p x y ≤ v := by
  Hint "Put the weighted sum into view so you can compare it with the bound."
  Hint (hidden := true) "Expand the definition of the lottery."
  Hint (hidden := true) "Try `unfold lottery`."
  unfold lottery
  Hint (strict := true) "Start with the first shortfall. What are the signs of its two factors?"
  Hint (strict := true) (hidden := true) "Here `hp.1` proves `0 ≤ p` and `sub_nonneg.mpr hx` proves `0 ≤ v - x`. Name their nonnegative product with `have` and `mul_nonneg`."
  Hint (strict := true) (hidden := true) "Try `have h₁ := mul_nonneg hp.1 (sub_nonneg.mpr hx)`."
  have h₁ := mul_nonneg hp.1 (sub_nonneg.mpr hx)
  Hint (strict := true) "The second payoff has weight `1 - p`. Use the upper bound on `p` this time."
  Hint (strict := true) (hidden := true) "Apply `sub_nonneg.mpr` to `hp.2` and `hy`. Then `mul_nonneg` shows that `(1 - p) * (v - y)` is nonnegative."
  Hint (strict := true) (hidden := true) "Try `have h₂ := mul_nonneg (sub_nonneg.mpr hp.2) (sub_nonneg.mpr hy)`."
  have h₂ := mul_nonneg (sub_nonneg.mpr hp.2) (sub_nonneg.mpr hy)
  Hint "Add the two weighted shortfalls. The terms involving `p * v` cancel."
  Hint (hidden := true) "Lean can combine the two product inequalities directly once their terms have been expanded."
  Hint (hidden := true) "Try `linarith`."
  linarith

NewTactic «have»
NewTheorem mul_nonneg sub_nonneg
