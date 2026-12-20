import Game.Metadata

open GT

World "Minimax"
Level 2
Title "A guaranteed floor"

Introduction "A random choice can guarantee a better expected payoff than either fixed face. Find one probability `p` of row heads that secures at least zero for every valid column probability `q`.

In `∃ p, prob p ∧ ∀ q, prob q → 0 ≤ pennies p q`, the row mixture comes first. It cannot depend on `q`. The arrow means “if the column probability is valid, then the lower bound holds.” The guarantee is about the average, even though an individual play can lose."

Statement : ∃ p, prob p ∧ ∀ q, prob q → 0 ≤ pennies p q := by
  Hint "Which row coin made the column player indifferent in the last world?"
  Hint (hidden := true) "Choose the fair coin. After the witness, leave two holes for its probability bounds and its payoff guarantee."
  Hint (hidden := true) "Try `refine ⟨1/2, ?_, ?_⟩`."
  refine ⟨1/2, ?_, ?_⟩
  Hint "Check that the proposed probability lies between zero and one."
  Hint (hidden := true) "Expand `prob` and evaluate both rational comparisons."
  Hint (hidden := true) "Try `norm_num [prob]`."
  norm_num [prob]
  Hint "The guarantee must work for every column mixture."
  Hint (hidden := true) "Give the opponent’s probability a name."
  Hint (hidden := true) "Try `intro q`."
  intro q
  Hint "The arrow allows us to assume this is a legal choice."
  Hint (hidden := true) "Name the assumption that `{q}` lies in the unit interval."
  Hint (hidden := true) "Try `intro hq`."
  intro hq
  Hint "Against row heads and row tails the opponent’s effects are opposite."
  Hint (hidden := true) "Expand the expected payoff into sums and products."
  Hint (hidden := true) "Try `unfold pennies lottery`."
  unfold pennies lottery
  Hint "The two equally weighted contributions cancel for any opponent."
  Hint (hidden := true) "After rearranging, the inequality is `0 ≤ 0`. No further use of the bounds is needed."
  Hint (hidden := true) "Try `linarith`."
  linarith
