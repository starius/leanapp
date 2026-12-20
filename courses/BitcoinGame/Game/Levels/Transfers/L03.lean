import Game.Doc.Transactions

World "Transfers"
Level 3

Title "One coin counted twice"

Introduction "The transaction `doubled` repeats the same input. Show that a duplicate fails before any signatures are considered."

open Bitcoin

Statement : basicChecks doubled = false := by
  Hint "The two outpoints are equal. Reduce the distinctness check."
  rfl
