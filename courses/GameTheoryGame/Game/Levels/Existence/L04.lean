import Game.Metadata

open GT

World "Existence"
Level 4
Title "A mixed deviation cannot help"

Introduction "If neither pure action can beat the current return `v`, could a player profit by changing to another mixture? An alternative uses weight `a` on the payoff `x` and weight `1-a` on `y`. The hypothesis `ha` gives both probability bounds, while `hx` and `hy` bound the returns.

The shortfalls `v - x` and `v - y` are nonnegative. Weighting them by the alternative probabilities keeps them nonnegative. Show that this rules out any improvement. This is the argument you used for `lottery` in the world on mixed strategies, now with real numbers. The result is saved as `mixed_bound` so that the final level can use it."

/-- Use `mixed_bound a x y v ha hx hy` to show `blend a x y ≤ v`. Here `ha` bounds the weight `a` between zero and one, while `hx` and `hy` bound the two pure returns by `v`. -/
TheoremDoc mixed_bound as "mixed_bound" in "Nash"

Statement mixed_bound (a x y v : ℝ) (ha : 0 ≤ a ∧ a ≤ 1) (hx : x ≤ v) (hy : y ≤ v) : blend a x y ≤ v := by
  Hint "Which two weighted payoffs would the proposed deviation earn on average?"
  Hint (hidden := true) "Expose the two terms in the mixture."
  Hint (hidden := true) "Try `unfold blend`."
  unfold blend
  Hint (strict := true) "How large is the first action’s weighted shortfall from `v`?"
  Hint (strict := true) (hidden := true) "Use `ha.1` for `0 ≤ a`. The proof `sub_nonneg.mpr hx` gives `0 ≤ v - x`. Multiply the nonnegative factors."
  Hint (strict := true) (hidden := true) "Try `have first := mul_nonneg ha.1 (sub_nonneg.mpr hx)`."
  have first := mul_nonneg ha.1 (sub_nonneg.mpr hx)
  Hint (strict := true) "The second action uses the remaining probability. Why is it nonnegative?"
  Hint (strict := true) (hidden := true) "Convert `ha.2` into `0 ≤ 1-a` and `hy` into `0 ≤ v-y`. Multiply these bounds."
  Hint (strict := true) (hidden := true) "Try `have second := mul_nonneg (sub_nonneg.mpr ha.2) (sub_nonneg.mpr hy)`."
  have second := mul_nonneg (sub_nonneg.mpr ha.2) (sub_nonneg.mpr hy)
  Hint "Adding both weighted shortfalls gives `v` minus the alternative mixture’s return."
  Hint (hidden := true) "Combine the two product bounds and collect the terms."
  Hint (hidden := true) "Try `linarith`."
  linarith
