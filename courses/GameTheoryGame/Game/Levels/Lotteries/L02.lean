import Game.Metadata

open GT

World "Lotteries"
Level 2
Title "A risky ticket"

Introduction "A ticket gives utility `9` with probability `1/3` and utility `0` otherwise. A sure prize has the same utility every time. What sure utility would give the same average as this ticket?

Write `lottery p x y` for `p * x + (1 - p) * y`. Each payoff is multiplied by its probability before summing. Find the rational number `v` equal to that average and show it exceeds `2`."

/-- The expected utility of two prizes is `lottery p x y = p * x + (1 - p) * y`. -/
DefinitionDoc GT.lottery as "lottery" insert "lottery"

Statement : ∃ v : ℚ, lottery (1/3) 9 0 = v ∧ 2 < v := by
  Hint "How much does the zero prize contribute to the average?"
  Hint (hidden := true) "Only one third of the nine counts toward the average. Supply that result as the witness."
  Hint (hidden := true) "Try `refine ⟨3, ?_⟩`."
  refine ⟨3, ?_⟩
  Hint "The goal asks for the average and a comparison with a sure alternative."
  Hint (hidden := true) "Separate the equality from the inequality."
  Hint (hidden := true) "Try `constructor`."
  constructor
  Hint "Expand the weighted sum and evaluate its two terms."
  Hint (hidden := true) "The tactic `norm_num` evaluates fractions. List `lottery` in brackets to expose its formula first."
  Hint (hidden := true) "Try `norm_num [lottery]`."
  norm_num [lottery]
  Hint "Compare the ticket’s average with the sure utility `2`."
  Hint (hidden := true) "The remaining comparison is between two explicit rational numbers."
  Hint (hidden := true) "Try `norm_num`."
  norm_num

NewTactic norm_num
NewDefinition GT.lottery
