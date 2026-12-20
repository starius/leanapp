import GameApi
import Game.Model

/-- Use `rfl` for an equality whose two sides compute to the same thing. For example, `(3, 2).1 = 3` holds because taking the first entry returns `3`. -/
TacticDoc rfl
/-- Use `decide` when Lean can compute whether the claim is true, for example `5 > 0`. For an unknown Boolean, first consider its two values separately. -/
TacticDoc decide
/-- For `∀ x, P x`, `intro a` fixes an arbitrary input named `a`. For `P → Q`, `intro h` assumes `P` under the name `h` and leaves `Q` to prove. -/
TacticDoc intro
/-- If `c : Bool`, `cases c` gives one goal with `false` and one with `true`. The expression `cases c <;> decide` tries `decide` on each resulting goal. -/
TacticDoc cases
/-- For `P ∧ Q`, enter `constructor` to make two goals. Prove `P` first, then `Q`. For `P ↔ Q` it creates the two directions of implication. -/
TacticDoc constructor
/-- Use `exact h` when the type of `h` is the goal. A function can supply evidence too. For example, if `h` proves a claim for every action, `exact h true` proves it for the second action. -/
TacticDoc exact
/-- If `h` proves `P → Q` and your goal is `Q`, then `apply h` leaves `P` to prove. A rule with several premises may produce several goals. -/
TacticDoc apply
/-- Use `unfold f` to replace a defined name by its formula. Add `at h` to do this in hypothesis `h`, or `at *` to do it throughout the proof state. -/
TacticDoc unfold
/-- If `h : a = b`, then `rw [h]` replaces `a` by `b` in the goal. Use `rw [← h]` for the other direction. A logical equivalence `P ↔ Q` can rewrite a proposition too. -/
TacticDoc rw
/-- Use `simp [f]` to expand `f` and simplify expressions such as a conditional with a known test. Include a fact in the brackets to use it during simplification. -/
TacticDoc simp
/-- To prove `∃ x, P x`, exhibit a value and prove it works. In `refine ⟨3, ?_⟩` the value is `3` and the placeholder `?_` leaves `P 3` as the next goal. The outer angle brackets build evidence. A pair of numbers uses ordinary parentheses. -/
TacticDoc refine
/-- Use `have h := evidence` to keep an intermediate result named `h` alongside the current goal. For a short proof with a stated type, write `have h : P := by …`. -/
TacticDoc «have»
/-- Given a universal hypothesis `h`, `specialize h x` replaces it by its consequence at `x`. To keep the general fact too, write `have hx := h x`. -/
TacticDoc specialize
/-- Use `by_cases h : P` to consider two possibilities. The first goal assumes `h : P`. The second assumes `h : ¬P`. -/
TacticDoc by_cases
/-- Use `omega` to combine bounds on integers or natural numbers, including strict inequalities and addition. First reduce any game-specific definitions to arithmetic. -/
TacticDoc omega
/-- Use `norm_num` to evaluate numerical expressions such as `(1/3 : ℚ) * 9`. Put definitions in brackets, as in `norm_num [lottery]`, to expose the arithmetic. -/
TacticDoc norm_num
/-- Use `ring` to prove a polynomial equality by expanding products and collecting terms. The letters may stand for unknown numbers. -/
TacticDoc ring
/-- Use `linarith` to combine linear equalities and inequalities from the goal and hypotheses. You can supply more facts explicitly with `linarith [h₁, h₂]`. -/
TacticDoc linarith
/-- Use `nlinarith` for arithmetic comparisons that also need facts about products or squares. Supply relevant bounds as hypotheses. -/
TacticDoc nlinarith
/-- For `h : ∃ x, P x`, `rcases h with ⟨x, hx⟩` gives the witness `x` and a proof `hx` that it works. The same pattern separates the parts of a conjunction. -/
TacticDoc rcases
/-- If `h : 0 ≤ x` and `k : 0 ≤ y`, then `mul_nonneg h k` proves `0 ≤ x * y`. -/
TheoremDoc mul_nonneg as "mul_nonneg" in "≤"
/-- The statement `0 ≤ x - y` is equivalent to `y ≤ x`. Given `h : y ≤ x`, the reverse implication `sub_nonneg.mpr h` proves the difference is nonnegative. -/
TheoremDoc sub_nonneg as "sub_nonneg" in "≤"
/-- If `h : y < x`, then `not_le_of_gt h` proves `¬ x ≤ y`. This can rule out a branch of a payment formula. -/
TheoremDoc not_le_of_gt as "not_le_of_gt" in "≤"
/-- The second input is no larger than the maximum. For example, `le_max_right x 0` proves `0 ≤ max x 0`. -/
TheoremDoc le_max_right as "le_max_right" in "≤"
/-- For `h : x ≤ y`, `max_eq_right h` rewrites `max x y` to `y`. -/
TheoremDoc max_eq_right as "max_eq_right" in "≤"
/-- For `h : y ≤ x`, `max_eq_left h` rewrites `max x y` to `x`. -/
TheoremDoc max_eq_left as "max_eq_left" in "≤"
/-- To prove `0 ≤ a / b`, `apply div_nonneg` asks for `0 ≤ a` and `0 ≤ b`. In probability calculations we also check separately that the denominator is positive. -/
TheoremDoc div_nonneg as "div_nonneg" in "≤"
/-- If `h : 0 < b`, then `(div_le_one h).mpr` turns a proof of `a ≤ b` into a proof of `a / b ≤ 1`. -/
TheoremDoc div_le_one as "div_le_one" in "≤"
/-- For a two-player table, `strategic_iff` converts the indexed Nash condition to `pureNash`. Every unilateral change affects exactly one row choice or one column choice. -/
TheoremDoc GT.strategic_iff as "strategic_iff" in "Nash"
/-- At a fixed point of the adjustment rule, neither pure action improves on the current mixture. The proof uses the identity that probability-weighted gains before clipping sum to zero. -/
TheoremDoc GT.fixedBest as "fixedBest" in "Nash"
