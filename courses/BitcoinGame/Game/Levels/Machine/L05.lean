import Game.Doc.Script

World "Machine"
Level 5

Title "False without an error"

Introduction "Opcode 135 compares two byte strings. Unequal items yield a false item on a successfully returned stack. A spend requires more."

open Bitcoin

Statement : execute [135] [[2],[3]] = .ok [[]] ∧ topTrue (.ok [[]]) = false := by
  Hint "An empty item on the stack differs from an empty stack."
  exact ⟨by decide +kernel, rfl⟩
