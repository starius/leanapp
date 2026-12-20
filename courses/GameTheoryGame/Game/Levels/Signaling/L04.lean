import Game.Metadata

open GT

World "Signaling"
Level 4
Title "Put the assessment together"

Introduction "Check all messages for both types, all hiring decisions for both messages and correct type identification along the separating path. Both messages occur, so there are no unused signals requiring extra beliefs."

/-- For each worker type compare the planned message with every other message, including the employer’s response to that alternative. -/
DefinitionDoc GT.senderIC as "senderIC" insert "senderIC"

Statement : ∃ send hire belief : Bool → Bool, senderIC send hire ∧ receiverIC belief hire ∧
    ∀ t, belief (send t) = t := by
  Hint "Here the message, the inferred type and the hiring decision all use the same Boolean code. Supply three functions, then split the incentive tests."
  refine ⟨fun t => t, fun m => m, fun m => m, ?_, ?_, ?_⟩
  · intro t m
    cases t <;> cases m <;> decide
  · intro m a
    cases m <;> cases a <;> decide
  · intro t
    rfl

Conclusion "The Boolean belief records certainty only. Pooling can leave a nontrivial posterior and require beliefs at an unused signal."

NewDefinition GT.senderIC
