import Game.Metadata

open GT

World "Existence"
Level 1
Title "The weighted gains cancel"

Introduction "The signed gain from selecting an action is its payoff minus the current average. Show that averaging these signed gains with the original probabilities gives zero."

/-- With real probability `p`, the expected payoff from the two pure returns `x` and `y` is `p*x + (1-p)*y`. -/
DefinitionDoc GT.blend as "blend" insert "blend"

Statement (p x y : ℝ) : p * (x - blend p x y) + (1-p) * (y - blend p x y) = 0 := by
  Hint "Unfold `blend` and expand the polynomial with `ring`."
  unfold blend
  ring

NewDefinition GT.blend
