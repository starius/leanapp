import Game.Metadata

open GT

World "Coalitions"
Level 2
Title "Average marginal contributions"

Introduction "The Shapley value averages what a player adds over arrival orders. The first partner adds `2` when arriving first and `10 - 4` when arriving second. Find both average contributions and verify the resulting allocation belongs to the core."

Statement : ∃ x y : ℚ, x = (2 + (10-4))/2 ∧ y = (4 + (10-2))/2 ∧ corePair x y := by
  Hint "Try `refine ⟨4, 6, ?_⟩` and evaluate the three conditions with `norm_num [corePair]`."
  refine ⟨4, 6, ?_⟩
  norm_num [corePair]

Conclusion "The Shapley value is in the core of this particular game. The two concepts need not agree in general."
