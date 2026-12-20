import Game.Metadata

open GT

World "Signaling"
Level 2
Title "Beliefs after a degree"

Introduction "Assume only the high type gets a degree. For a prior high-type probability `p > 0`, Bayes’ rule divides the probability of high type and degree by the probability of a degree. Prove the posterior is one."

Statement (p : ℚ) (lo : 0 < p) (hi : p < 1) : p / (p + (1-p)*0) = 1 := by
  Hint "Use `simp [lo.ne']` to remove the zero likelihood and cancel the nonzero denominator."
  simp [lo.ne']
