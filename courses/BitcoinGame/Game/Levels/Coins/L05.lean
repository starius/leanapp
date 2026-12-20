import Game.Doc.Transactions

World "Coins"
Level 5

Title "Consume exactly once"

Introduction "The fixture `after` assumes a successful script check and a fresh output ID. Verify that the old coin is gone and the new output carries 4,700 satoshis."

open Bitcoin

Statement : (after.bind fun v => v old) = none ∧ (after.bind fun v => (v fresh).map Coin.value) = some 4700 := by
  Hint "Inspect both lookups in the updated view. Each computes by reduction."
  exact ⟨rfl, rfl⟩
