import Game.Doc.Script

World "Spending"
Level 5

Title "Key or script?"

Introduction "After removing any annex, one remaining witness item selects a key-path check. Two or more select a script and control block. Classify both shapes."

open Bitcoin

Statement (sig code control : Bytes) : tapPath [sig] = .key ∧ tapPath [code,control] = .script := by
  Hint "Only the number of items matters for this routing step."
  exact ⟨rfl, rfl⟩
