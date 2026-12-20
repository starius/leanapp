import Game.Doc.Script

World "Machine"
Level 4

Title "Choose a branch"

Introduction "This program is `IF 2 ELSE 3 ENDIF`. The initial item is the empty byte string. Which branch leaves a value?"

open Bitcoin

Statement : ∃ n : UInt8, execute [99,82,103,83,104] [[]] = .ok [[n]] := by
  Hint "The condition is popped. An empty byte string selects the second branch."
  exact ⟨3, by decide +kernel⟩
