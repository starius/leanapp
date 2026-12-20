import Game.Metadata

open GT

World "Existence"
Level 2
Title "A safe denominator"

Introduction "The adjustment adds only positive gains. Show that its normalizing denominator is positive, even if the original probability is zero or one."

/-- The adjustment uses only the positive part of the first action’s gain. Negative gains are clipped to zero. -/
DefinitionDoc GT.gain as "gain" insert "gain"

/-- Add each action’s nonnegative gain to its current probability, then divide by the new total mass. This returns the updated first probability. -/
DefinitionDoc GT.adjust as "adjust" insert "adjust"

Statement (p x y : ℝ) : 0 < 1 + gain p x y + gain (1-p) y x := by
  Hint "Unfold `gain`. Use `le_max_right` to bound each clipped gain from below by zero."
  unfold gain
  linarith [le_max_right (x - blend p x y) (0:ℝ), le_max_right (y - blend (1-p) y x) (0:ℝ)]

NewDefinition GT.gain GT.adjust
NewTheorem le_max_right
