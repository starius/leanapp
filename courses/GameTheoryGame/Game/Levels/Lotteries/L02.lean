import Game.Metadata

open GT

World "Lotteries"
Level 2
Title "A risky ticket"

Introduction "A ticket pays utility `9` with probability `1/3` and `0` otherwise. Find a sure utility with the same expected value."

/-- The expected utility of two prizes is `lottery p x y = p * x + (1 - p) * y`. -/
DefinitionDoc GT.lottery as "lottery" insert "lottery"

Statement : ∃ v : ℚ, lottery (1/3) 9 0 = v ∧ 2 < v := by
  Hint "Choose the weighted average as a witness. Evaluate the fractions with `norm_num [lottery]`."
  refine ⟨3, ?_⟩
  constructor <;> norm_num [lottery]

NewTactic norm_num
NewDefinition GT.lottery
