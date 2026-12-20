import Game.Doc.Blocks

World "Clocks"
Level 3

Title "A relative delay"

Introduction "For a version 2 transaction with BIP68 active, a sequence of 3 waits three blocks. Find the earliest height for a coin created at height 200."

open Bitcoin

Statement : ∃ h, oldEnough true 2 3 200 0 h 0 = true ∧ oldEnough true 2 3 200 0 (h-1) 0 = false := by
  Hint "Try the birth height plus the delay. Give the height and a proof with `by decide`."
  exact ⟨203, by decide⟩

NewDefinition Bitcoin.oldEnough
