import Game.Metadata

open GT

World "Coalitions"
Level 1
Title "Which splits survive?"

Introduction "If the first partner takes `x`, the second gets `10 - x`. Characterize the full interval of core allocations."

/-- The partners divide `10` and receive at least their respective outside options of `2` and `4`. -/
DefinitionDoc GT.corePair as "corePair" insert "corePair"

Statement (x : ℚ) : corePair x (10-x) ↔ 2 ≤ x ∧ x ≤ 6 := by
  Hint "Unfold `corePair`. The second partner’s outside option puts an upper bound on the first share."
  unfold corePair
  constructor
  · intro h
    constructor <;> linarith [h.2.1, h.2.2]
  · intro h
    refine ⟨?_, h.1, ?_⟩ <;> linarith [h.2]

NewDefinition GT.corePair
