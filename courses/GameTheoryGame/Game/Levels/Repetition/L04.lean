import Game.Metadata

open GT

World "Repetition"
Level 4
Title "Is punishment credible?"

Introduction "During punishment the opponent defects regardless of your action. Compare cooperating once for `0` and then earning `1` forever with continuing to defect for `1` each round."

Statement (d : ℚ) (lo : 0 ≤ d) (hi : d < 1) : (1-d)*0 + d*1 < 1 := by
  Hint "Use the upper bound on the discount factor."
  linarith

Conclusion "These are one-period incentive checks. Concluding optimality against all future deviations also requires a one-shot deviation principle or a separate proof."
