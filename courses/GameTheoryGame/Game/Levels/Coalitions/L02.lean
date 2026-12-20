import Game.Metadata

open GT

World "Coalitions"
Level 2
Title "Average marginal contributions"

Introduction "The core allows many divisions. The Shapley value chooses shares by averaging marginal contributions. A player’s marginal contribution is the increase in the group’s value when that player joins. Start with value zero and give both arrival orders equal weight.

| Arrival order | A adds | B adds |
|---|---|---|
| A then B | `2` | `10 - 2` |
| B then A | `10 - 4` | `4` |

For example, if B is already earning four, A’s arrival raises the value from four to ten. Compute the two averages, supply them as `x` and `y`, and verify that the division is also in the core of this game."

Statement : ∃ x y : ℚ, x = (2 + (10-4))/2 ∧ y = (4 + (10-2))/2 ∧ corePair x y := by
  Hint "How much does each partner add on average over the two orders?"
  Hint (hidden := true) "Average A’s contributions of two and six, then B’s contributions of eight and four. Supply the two shares as witnesses."
  Hint (hidden := true) "Try `refine ⟨4, 6, ?_⟩`."
  refine ⟨4, 6, ?_⟩
  Hint "The shares must agree with their contribution formulas before we test the core."
  Hint (hidden := true) "Separate A’s equation from the other two claims."
  Hint (hidden := true) "Try `constructor`."
  constructor
  Hint "A contributes two alone and six after B."
  Hint (hidden := true) "Evaluate the first rational average."
  Hint (hidden := true) "Try `norm_num`."
  norm_num
  Hint "Two claims remain, one about B’s contribution and one about the division as a whole."
  Hint (hidden := true) "Split the remaining conjunction."
  Hint (hidden := true) "Try `constructor`."
  constructor
  Hint "B contributes four alone and eight after A."
  Hint (hidden := true) "Check the second average."
  Hint (hidden := true) "Try `norm_num`."
  norm_num
  Hint "Would either partner rather leave, and have we paid out all ten?"
  Hint (hidden := true) "Expand the core test and check the three numerical conditions."
  Hint (hidden := true) "Try `norm_num [corePair]`."
  norm_num [corePair]

Conclusion "The Shapley value is in the core of this particular game. The two concepts need not agree in general."
