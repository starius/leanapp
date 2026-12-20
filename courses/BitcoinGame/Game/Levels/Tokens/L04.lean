import Game.Doc.Script

World "Tokens"
Level 4

Title "Negative zero"

Introduction "Script numbers use the high bit of the final byte as a sign. The single byte 128 represents negative zero. Find its number and truth value."

open Bitcoin

Statement : scriptInt [128] = 0 ∧ truth [128] = false := by
  Hint "Check the number and Boolean separately."
  exact ⟨rfl, rfl⟩

NewDefinition Bitcoin.truth
