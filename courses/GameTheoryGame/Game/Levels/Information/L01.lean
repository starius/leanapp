import Game.Metadata

open GT

World "Information"
Level 1
Title "Read a chance node"

Introduction "A machine finishes on time with probability `3/4`. Success earns `8`. Failure incurs a penalty of `4`, so the failure payoff is `-4`. Chance is not a strategic player. It simply follows the stated probabilities.

The expression `lottery (3/4) 8 (-4)` weights each payoff by its chance. Find the expected return `v` and compare it with receiving four for sure. This comparison assumes these figures are the utilities used to evaluate risk."

Statement : ∃ v : ℚ, lottery (3/4) 8 (-4) = v ∧ 4 < v := by
  Hint "What is the missing probability of failure? Remember the sign of the penalty."
  Hint (hidden := true) "Success contributes `(3/4) * 8` and failure contributes `(1/4) * (-4)`. Add these before choosing your witness."
  Hint (hidden := true) "Try `refine ⟨5, ?_⟩`."
  refine ⟨5, ?_⟩
  Hint "The claim asks for two checks on the proposed value."
  Hint (hidden := true) "Separate the expected return from the comparison."
  Hint (hidden := true) "Try `constructor`."
  constructor
  Hint "Does the weighted average equal the value you chose?"
  Hint (hidden := true) "Evaluate the arithmetic after expanding the lottery."
  Hint (hidden := true) "Try `norm_num [lottery]`."
  norm_num [lottery]
  Hint "Compare the resulting average with the sure four."
  Hint (hidden := true) "Both sides are explicit numbers."
  Hint (hidden := true) "Try `norm_num`."
  norm_num
