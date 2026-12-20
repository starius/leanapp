import Game.Doc.Transactions

World "Transfers"
Level 1

Title "Which output?"

Introduction "An outpoint pairs a transaction ID with a zero-based index. Our invented payment spends output zero of transaction 42. Recover that index."

open Bitcoin

Statement : ∃ k : UInt32, prevouts payment = [⟨42, k⟩] := by
  Hint "Give the index and a proof of the resulting list."
  exact ⟨0, rfl⟩

NewDefinition Bitcoin.payment
