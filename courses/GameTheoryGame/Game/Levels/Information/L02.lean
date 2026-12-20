import Game.Metadata

open GT

World "Information"
Level 2
Title "A hidden state"

Introduction "A hidden bit is either `false` or `true`. To describe what a player would guess in each state, use `plan : Bool → Bool`. Both states look identical to the player. A legal pure plan must therefore satisfy `blind plan`, meaning `plan false = plan true`.

Prove that no such plan guesses correctly in both states. The negation in `¬ ∀ state, plan state = state` rules out perfect accuracy, even though some guesses may be right."

/-- The hidden states belong to the same information set. A legal pure plan chooses the same action in both. -/
DefinitionDoc GT.blind as "blind" insert "blind"

Statement (plan : Bool → Bool) (same : blind plan) : ¬ ∀ state, plan state = state := by
  Hint "Suppose the same guess were correct in both states. What would it have to equal?"
  Hint (hidden := true) "Assume the universal claim as a hypothesis."
  Hint (hidden := true) "Try `intro right`."
  intro right
  Hint "Translate the information restriction into an equality between the two guesses."
  Hint (hidden := true) "Expand `blind` only in the given hypothesis `same`."
  Hint (hidden := true) "Try `unfold blind at same`."
  unfold blind at same
  Hint "Replace each guess in that equality by the state it is supposed to predict correctly."
  Hint (hidden := true) "Apply the accuracy hypothesis at `false` and at `true`, then rewrite both occurrences in `same`."
  Hint (hidden := true) "Try `rw [{right} false, {right} true] at same`."
  rw [right false, right true] at same
  Hint "Can the two different Boolean values be equal?"
  Hint (hidden := true) "The tactic `cases` on impossible equality evidence closes the contradiction."
  Hint (hidden := true) "Try `cases same`."
  cases same

NewDefinition GT.blind
