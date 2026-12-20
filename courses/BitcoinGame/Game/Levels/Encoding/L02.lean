import Game.Doc.Transactions

World "Encoding"
Level 2

Title "Count the items"

Introduction "A witness stack with one empty byte string differs from an empty stack. Check the count and item length."

open Bitcoin

Statement : witnessBytes [[]] = [1, 0] ∧ witnessBytes [] = [0] := by
  Hint "The first byte counts items. Only an existing item needs a length."
  exact ⟨rfl, rfl⟩
