import Game.Metadata

open GT

World "Dominance"
Level 1
Title "Defect against either action"

Introduction "Defection earns `5` against cooperation and `1` against defection. Check that the row firm strictly prefers to defect in both cases."

Statement : ∀ c, (dilemma false c).1 < (dilemma true c).1 := by
  Hint "Fix the column choice with `intro c`, then check both cases with `cases c <;> decide`."
  intro c
  cases c <;> decide

NewTactic intro cases
