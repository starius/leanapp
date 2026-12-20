import Game.Metadata

open GT

World "Information"
Level 1
Title "Read a chance node"

Introduction "A machine finishes a job on time with probability `3/4`. The reward for success is `8` and the penalty for failure is `4`. Find the expected return and check it beats a sure `4`."

Statement : ∃ v : ℚ, lottery (3/4) 8 (-4) = v ∧ 4 < v := by
  Hint "Give the weighted average as a witness, then evaluate with `norm_num [lottery]`."
  refine ⟨5, ?_⟩
  constructor <;> norm_num [lottery]
