import Game.Metadata

open GT

World "Existence"
Level 2
Title "A safe denominator"

Introduction "To shift weight toward better actions, keep only positive gains. The maximum `max d 0` equals `d` when `d` is positive and zero otherwise. Define `gain p x y = max (x - blend p x y) 0`. To calculate the second action’s gain, reverse the payoffs and use its probability `1-p`, giving `gain (1-p) y x`.

Add each gain to the corresponding probability. Since the original probabilities sum to one, the new total weight is `1 + gain p x y + gain (1-p) y x`. The rule `adjust p x y` divides the first updated weight by this total to recover a probability.

Prove that the denominator is strictly positive. This must hold even when neither action offers any improvement."

/-- The nonnegative improvement `gain p x y` is `max (x - blend p x y) 0`. Swapping the actions gives `gain (1-p) y x` for the second one. -/
DefinitionDoc GT.gain as "gain" insert "gain"

/-- The updated first probability is `(p + gain p x y) / (1 + gain p x y + gain (1-p) y x)`. Both actions gain weight if profitable, then all weights are divided by the new total. -/
DefinitionDoc GT.adjust as "adjust" insert "adjust"

Statement (p x y : ℝ) : 0 < 1 + gain p x y + gain (1-p) y x := by
  Hint "Can the clipped gain of an unattractive action ever be negative?"
  Hint (hidden := true) "Expand both gains into maxima so that their lower bounds are visible."
  Hint (hidden := true) "Try `unfold gain`."
  unfold gain
  Hint (strict := true) "The first maximum includes zero as a possible value."
  Hint (strict := true) (hidden := true) "The rule `le_max_right d 0` proves `0 ≤ max d 0`. Here `(0 : ℝ)` specifies a real zero."
  Hint (strict := true) (hidden := true) "Try `have first := le_max_right (x - blend p x y) (0 : ℝ)`."
  have first := le_max_right (x - blend p x y) (0 : ℝ)
  Hint (strict := true) "For the second maximum, which payoff and which probability come first?"
  Hint (strict := true) (hidden := true) "Apply the same rule to the signed gain of the action paying `y`."
  Hint (strict := true) (hidden := true) "Try `have second := le_max_right (y - blend (1-p) y x) (0 : ℝ)`."
  have second := le_max_right (y - blend (1-p) y x) (0 : ℝ)
  Hint "Even if both maxima vanish, the original unit of probability remains."
  Hint (hidden := true) "Combine the two nonnegative bounds with the constant one."
  Hint (hidden := true) "Try `linarith`."
  linarith

NewDefinition GT.gain GT.adjust
NewTheorem le_max_right
