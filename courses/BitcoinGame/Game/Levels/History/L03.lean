import Game.Doc.Chain

World "History"
Level 3

Title "Switch the time source"

Introduction "At height 419,328 BIP113 changed which clock applies to absolute time locks. Show the switch from block time to the parent median."

open Bitcoin

Statement (t median : Nat) : clockAt 419327 t median = t ∧ clockAt 419328 t median = median := by
  Hint "Both heights are known even though the two timestamps are arbitrary."
  exact ⟨rfl, rfl⟩
