import Game.Metadata

open GT

World "Existence"
Level 1
Title "The weighted gains cancel"

Introduction "Hold the opponent’s strategy fixed. Suppose the two pure actions would earn `x` and `y`. Our expected payoff when using the first action with probability `p` is `blend p x y = p * x + (1-p) * y`. We now allow real numbers, written `ℝ`, including probabilities that are not rational.

The signed gain from switching to the first pure action is its payoff `x` minus that average. The second action’s gain uses `y` instead. A negative gain means a loss.

Prove that the weighted average of the two signed gains is zero. This identity explains why a mixture cannot put positive weight only on actions that beat its own average. The algebra holds for every real `p`, even though only values in the unit interval are probabilities."

/-- For a real probability `p`, `blend p x y` is the expected return `p * x + (1-p) * y`. The first pure action pays `x` and the other pays `y`. -/
DefinitionDoc GT.blend as "blend" insert "blend"

Statement (p x y : ℝ) : p * (x - blend p x y) + (1-p) * (y - blend p x y) = 0 := by
  Hint "What do you get by averaging the original returns and subtracting their common average?"
  Hint (hidden := true) "Replace both occurrences of `blend` by the weighted sum they represent."
  Hint (hidden := true) "Try `unfold blend`."
  unfold blend
  Hint "The common average is subtracted with total weight `p + (1-p) = 1`."
  Hint (hidden := true) "Expand products and collect terms to check the identity."
  Hint (hidden := true) "Try `ring`."
  ring

NewDefinition GT.blend
