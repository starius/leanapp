import Game.Doc.Script

World "Machine"
Level 2

Title "Addition"

Introduction "Opcode 147 is `OP_ADD`. It consumes two numbers and pushes their sum. Predict the new top while preserving the deeper item."

open Bitcoin

Statement : ∃ n : UInt8, execute [147] [[3],[2],[9]] = .ok [[n],[9]] := by
  Hint "The item 9 does not take part in the addition."
  exact ⟨5, by decide +kernel⟩
