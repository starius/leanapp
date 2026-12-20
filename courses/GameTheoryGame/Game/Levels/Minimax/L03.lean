import Game.Metadata

open GT

World "Minimax"
Level 3
Title "A finite minimax certificate"

Introduction "Give the two mixtures that secure the same value. The universal tests cover each opponent’s entire rational interval of mixtures."

/-- The two mixtures are valid. The row guarantees at least `v` against any column and the column holds every row to at most `v`. -/
DefinitionDoc GT.fairSaddle as "fairSaddle" insert "fairSaddle"

Statement : ∃ p q, fairSaddle p q 0 := by
  Hint "Use both fair coins. Separate probability checks from payoff inequalities and expand `pennies` and `lottery`."
  refine ⟨1/2, 1/2, ?_, ?_, ?_, ?_⟩
  · norm_num [prob]
  · norm_num [prob]
  · intro b hb
    unfold pennies lottery
    linarith
  · intro a ha
    unfold pennies lottery
    linarith

NewDefinition GT.fairSaddle
