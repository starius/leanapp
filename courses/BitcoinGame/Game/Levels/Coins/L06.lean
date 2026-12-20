import Game.Doc.Transactions

World "Coins"
Level 6

Title "Try the same input again"

Introduction "Spending the same outpoint from the updated view must fail even with authorization. The new destination here is unused."

open Bitcoin

Statement : (after.bind fun v => move v 201 old ⟨108, 0⟩ paying true) = none := by
  Hint "The first lookup in the second transition finds no coin."
  rfl

Conclusion "We assumed authorization. Next, inspect the bytes that determine it."
