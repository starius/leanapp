import Game.Metadata

open GT

World "Signaling"
Level 2
Title "Beliefs after a degree"

Introduction "A prior is a probability before seeing the signal. Let `p` be the prior probability of a high type. The bounds `lo` and `hi` say both types occur. Suppose every high worker and no low worker gets a degree.

The posterior is the updated probability after a signal. By Bayes’ rule, among degree holders the high-type fraction is the probability of being high and having a degree, divided by the probability of having a degree. The numerator is `p * 1 = p`. The denominator also includes low workers with degrees, contributing `(1-p) * 0`.

Prove that observing a degree makes the employer certain of high productivity. Why does `0 < p` matter when taking this ratio?"

Statement (p : ℚ) (lo : 0 < p) (hi : p < 1) : p / (p + (1-p)*0) = 1 := by
  Hint (strict := true) "We need a degree to be possible before we can condition on one."
  Hint (strict := true) (hidden := true) "A strictly positive probability is nonzero. The projection `lo.ne'` gives `p ≠ 0` in the order needed for cancellation."
  Hint (strict := true) (hidden := true) "Try `have nonzero := lo.ne'`."
  have nonzero := lo.ne'
  Hint "Low workers contribute no mass to the denominator. What fraction remains?"
  Hint (hidden := true) "Simplify the multiplication by zero, then let `simp` use `{nonzero}` to cancel `p / p`."
  Hint (hidden := true) "Try `simp [{nonzero}]`."
  simp [nonzero]
