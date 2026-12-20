import GameApi
import Game.Model

/-- `rfl` checks an equality by evaluating both sides. -/
TacticDoc rfl
/-- `decide` checks a closed claim by finite computation. -/
TacticDoc decide
/-- `intro x` fixes an arbitrary choice or assumes the next premise. -/
TacticDoc intro
/-- `cases a` separates the possible values of an action or a piece of evidence. -/
TacticDoc cases
/-- `constructor` separates the two parts of a conjunction or equivalence. -/
TacticDoc constructor
/-- `exact h` supplies evidence that proves the goal. -/
TacticDoc exact
/-- `apply h` reduces the goal to the hypotheses needed by a rule. -/
TacticDoc apply
/-- `unfold f` replaces a name by its definition. -/
TacticDoc unfold
/-- `rw [h]` substitutes using an equality or equivalence. -/
TacticDoc rw
/-- `simp [f]` evaluates a definition and simplifies the result. -/
TacticDoc simp
/-- `refine ⟨a, ?_⟩` chooses a witness and leaves its property to prove. -/
TacticDoc refine
/-- `have h := ...` names an intermediate conclusion. -/
TacticDoc «have»
/-- `specialize h x` applies a general claim to one particular choice. -/
TacticDoc specialize
/-- `by_cases h : P` treats the cases where a condition holds and where it fails. -/
TacticDoc by_cases
/-- `omega` solves linear arithmetic over integers or natural numbers. -/
TacticDoc omega
/-- `norm_num` checks numerical operations, including rational fractions. -/
TacticDoc norm_num
/-- `ring` verifies a polynomial identity by expanding both sides. -/
TacticDoc ring
/-- `linarith` combines linear comparisons to prove an inequality. -/
TacticDoc linarith
/-- `nlinarith` also uses polynomial identities and products. -/
TacticDoc nlinarith
/-- `rcases h with ⟨x, hx⟩` unpacks a witness and its evidence. -/
TacticDoc rcases
/-- `mul_nonneg h k` shows that a product of nonnegative factors is nonnegative. -/
TheoremDoc mul_nonneg as "mul_nonneg" in "≤"
/-- A nonnegative difference follows from the corresponding comparison. -/
TheoremDoc sub_nonneg as "sub_nonneg" in "≤"
/-- A strict inequality rules out the reverse weak inequality. -/
TheoremDoc not_le_of_gt as "not_le_of_gt" in "≤"
/-- A maximum is at least its second argument. -/
TheoremDoc le_max_right as "le_max_right" in "≤"
/-- A maximum equals its right argument when the left one is no larger. -/
TheoremDoc max_eq_right as "max_eq_right" in "≤"
/-- A maximum equals its left argument when the right one is no larger. -/
TheoremDoc max_eq_left as "max_eq_left" in "≤"
/-- A quotient with nonnegative numerator and denominator is nonnegative. -/
TheoremDoc div_nonneg as "div_nonneg" in "≤"
/-- Division by a positive denominator gives at most one when the numerator is at most the denominator. -/
TheoremDoc div_le_one as "div_le_one" in "≤"
/-- The two best-response tests are equivalent to checking each unilateral deviation in the full strategic game. -/
TheoremDoc GT.strategic_iff as "strategic_iff" in "Nash"
/-- At a fixed point of the adjustment rule, neither pure action improves on the current mixture. The proof uses the identity that probability-weighted gains before clipping sum to zero. -/
TheoremDoc GT.fixedBest as "fixedBest" in "Nash"
