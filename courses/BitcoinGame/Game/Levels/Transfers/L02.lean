import Game.Doc.Transactions

World "Transfers"
Level 2

Title "Readable but invalid"

Introduction "A zero-input, zero-output object has a byte representation. It fails even our first checks. Prove both facts."

open Bitcoin

Statement : stripped emptyTx = [1,0,0,0,0,0,0,0,0,0] ∧ basicChecks emptyTx = false := by
  Hint "The version takes four bytes, the two counts one each, and locktime four."
  exact ⟨rfl, rfl⟩

NewDefinition Bitcoin.basicChecks
