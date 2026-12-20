import Game.Doc.Transactions

World "Coins"
Level 2

Title "Where are the fees?"

Introduction "The coin pays for one output of 4,700 satoshis. Find the difference. Fees are implicit."

open Bitcoin

Statement : ∃ f, fee original.value (outputTotal payment) = f ∧ f = 300 := by
  Hint "Supply a fee in satoshis and two equalities."
  exact ⟨300, rfl, rfl⟩

NewDefinition Bitcoin.fee
