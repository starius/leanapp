import Game.Doc.Wire

World "Lengths"
Level 1

Title "The last single byte"

Introduction "Work out which count still fits in one byte. Give it as a witness using `exact ⟨number, rfl⟩`."

open Bitcoin

Statement : ∃ n : UInt64, compact n = [252] := by
  Hint "The byte 252 still stands for itself."
  exact ⟨252, rfl⟩

NewDefinition Bitcoin.compact
