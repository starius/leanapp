import Game.Metadata

open GT

World "PureNash"
Level 3
Title "A Pareto improvement"

Introduction "A Pareto improvement benefits someone without hurting anyone. Find a profile where both firms earn strictly more than in the equilibrium just proved."

Statement : ∃ r c, (dilemma true true).1 < (dilemma r c).1 ∧
    (dilemma true true).2 < (dilemma r c).2 := by
  Hint "Try mutual cooperation as a joint change. Give two witnesses with `refine ⟨false, false, ?_⟩`."
  refine ⟨false, false, ?_⟩
  constructor <;> decide
