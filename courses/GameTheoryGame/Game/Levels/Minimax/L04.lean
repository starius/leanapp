import Game.Metadata

open GT

World "Minimax"
Level 4
Title "Why the value is unique"

Introduction "Could two different saddle points give different game values? The hypothesis `h` certifies row and column probabilities `p, q` with value `v`. The hypothesis `k` certifies `r, s` with value `w`. Each certificate contains two validity facts followed by a lower and an upper guarantee.

Cross the two pairs. If row `p` plays column `s`, the same payoff must be at least `v` and at most `w`. Find a second matchup to get the opposite comparison. Prove the values equal without assuming the strategies equal."

Statement (p q r s v w : ℚ) (h : fairSaddle p q v) (k : fairSaddle r s w) : v = w := by
  Hint (strict := true) "Extract the four pieces of the first certificate so that you can apply its guarantees."
  Hint (strict := true) (hidden := true) "The tactic `rcases` names the fields of a conjunction. Use names for the two valid probabilities followed by names for the floor and ceiling."
  Hint (strict := true) (hidden := true) "Try `rcases h with ⟨hp, hq, low, high⟩`."
  rcases h with ⟨hp, hq, low, high⟩
  Hint (strict := true) "You also need the second certificate’s floor and ceiling."
  Hint (strict := true) (hidden := true) "Unpack it in the same order, choosing fresh names."
  Hint (strict := true) (hidden := true) "Try `rcases k with ⟨hr, hs, low₂, high₂⟩`."
  rcases k with ⟨hr, hs, low₂, high₂⟩
  Hint (strict := true) "Start the comparison at `pennies p s`. Which floor applies to that row?"
  Hint (strict := true) (hidden := true) "The first lower guarantee takes a column probability and proof that it is valid. Supply `s` and `{hs}`."
  Hint (strict := true) (hidden := true) "Try `have vs := {low} s {hs}`."
  have vs := low s hs
  Hint (strict := true) "At the same matchup, which ceiling applies to the column?"
  Hint (strict := true) (hidden := true) "Apply the second upper guarantee to `p` and `{hp}`."
  Hint (strict := true) (hidden := true) "Try `have sw := {high₂} p {hp}`."
  have sw := high₂ p hp
  Hint (strict := true) "Cross the other way. What lower bound holds for `pennies r q`?"
  Hint (strict := true) (hidden := true) "Test the second row guarantee against the first column."
  Hint (strict := true) (hidden := true) "Try `have wr := {low₂} q {hq}`."
  have wr := low₂ q hq
  Hint (strict := true) "Bound that second matchup from above as well."
  Hint (strict := true) (hidden := true) "Test the first column guarantee against the second row."
  Hint (strict := true) (hidden := true) "Try `have rv := {high} r {hr}`."
  have rv := high r hr
  Hint "One payoff sits between `v` and `w`, the other between `w` and `v`."
  Hint (hidden := true) "Combine the four inequalities. Both values must coincide."
  Hint (hidden := true) "Try `linarith`."
  linarith

Conclusion "This argument certifies a value when the bounds meet. The general minimax theorem proves that optimal mixed strategies exist for every nonempty finite two-player zero-sum game."

NewTactic rcases
