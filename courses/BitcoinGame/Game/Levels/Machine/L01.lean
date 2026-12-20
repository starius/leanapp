import Game.Doc.Script

World "Machine"
Level 1

Title "Push two numbers"

Introduction "The unlocking program pushes 2, then 3. Find the top item and the one below it."

open Bitcoin

Statement : ∃ a b : UInt8, execute [82,83] [] = .ok [[a],[b]] := by
  Hint "Give the top byte first, then the lower byte, followed by `by decide +kernel`."
  exact ⟨3, 2, by decide +kernel⟩

NewDefinition Bitcoin.execute
