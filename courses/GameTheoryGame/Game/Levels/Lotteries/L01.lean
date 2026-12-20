import Game.Metadata

open GT

World "Lotteries"
Level 1
Title "The other outcome"

Introduction "If the first outcome occurs with probability `p`, its complement has probability `1 - p`. Prove the complement is valid and the weights sum to one."

/-- A valid probability `p` satisfies both `0 ≤ p` and `p ≤ 1`. -/
DefinitionDoc GT.prob as "prob" insert "prob"

Statement (p : ℚ) (h : prob p) : prob (1 - p) ∧ p + (1 - p) = 1 := by
  Hint "Unfold `prob` in the goal and in `h`. Separate the bounds and let `linarith` combine the inequalities."
  unfold prob at *
  constructor
  · constructor <;> linarith
  · linarith

NewTactic linarith
NewDefinition GT.prob
