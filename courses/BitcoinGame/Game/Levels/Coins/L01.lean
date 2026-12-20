import Game.Doc.Transactions

World "Coins"
Level 1

Title "The hundredth block"

Introduction "Our 5,000 satoshi coin came from a coinbase at height 100. Test maturity immediately before and at the first eligible height."

open Bitcoin

Statement : mature original 199 = false ∧ mature original 200 = true := by
  Hint "Check whether the creation height plus 100 has been reached."
  exact ⟨rfl, rfl⟩

NewDefinition Bitcoin.mature
