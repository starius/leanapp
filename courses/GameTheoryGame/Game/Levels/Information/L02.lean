import Game.Metadata

open GT

World "Information"
Level 2
Title "A hidden state"

Introduction "Suppose you must guess a bit without seeing it. Prove that no legal pure plan can be correct in both states."

/-- The hidden states belong to the same information set. A legal pure plan chooses the same action in both. -/
DefinitionDoc GT.blind as "blind" insert "blind"

Statement (plan : Bool → Bool) (same : blind plan) : ¬ ∀ state, plan state = state := by
  Hint "Assume perfect accuracy. Rewrite the common-action condition using the two predictions."
  intro right
  unfold blind at same
  rw [right false, right true] at same
  cases same

NewDefinition GT.blind
