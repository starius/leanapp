import Game.Metadata

open GT

World "Lotteries"
Level 1
Title "The other outcome"

Introduction "A ticket either wins or loses. If it wins with probability `p`, all remaining probability belongs to losing. For example, if `p = 1/4` then losing has probability `3/4`.

The name `prob p` abbreviates `0 ≤ p ∧ p ≤ 1`. The hypothesis `h` gives these two bounds. Show that the complementary probability `1 - p` also lies between zero and one and that the two probabilities add up to one."

/-- A valid probability `p` satisfies both `0 ≤ p` and `p ≤ 1`. -/
DefinitionDoc GT.prob as "prob" insert "prob"

Statement (p : ℚ) (h : prob p) : prob (1 - p) ∧ p + (1 - p) = 1 := by
  Hint "What does it mean for each of these numbers to be a valid probability?"
  Hint (hidden := true) "Expand `prob` in both the goal and the given hypothesis. The suffix `at *` means everywhere in the proof state."
  Hint (hidden := true) "Try `unfold prob at *`."
  unfold prob at *
  Hint "First verify the bounds, then verify the sum."
  Hint (hidden := true) "Split the outer “and” to leave the two bounds together."
  Hint (hidden := true) "Try `constructor`."
  constructor
  Hint "The complement needs a lower and an upper bound."
  Hint (hidden := true) "Split this second conjunction."
  Hint (hidden := true) "Try `constructor`."
  constructor
  Hint "If the chance of winning is at most one, how small could the remainder be?"
  Hint (hidden := true) "The bound `p ≤ 1` gives `0 ≤ 1 - p`. The tactic `linarith` combines linear comparisons from the hypotheses."
  Hint (hidden := true) "Try `linarith`."
  linarith
  Hint "Subtracting a nonnegative probability from one cannot increase it."
  Hint (hidden := true) "Use the other half of `h`, namely `0 ≤ p`."
  Hint (hidden := true) "Try `linarith`."
  linarith
  Hint "Now check the total probability."
  Hint (hidden := true) "In `p + (1 - p)` the two occurrences of `p` cancel."
  Hint (hidden := true) "Try `linarith`."
  linarith

NewTactic linarith
NewDefinition GT.prob
