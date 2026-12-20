import Game.Doc.Transactions

World "Coins"
Level 4

Title "A failed authorization"

Introduction "Assume the structural and time checks passed. The spending condition still has to succeed. Show that a failed check returns no new coin set."

open Bitcoin

Statement : move before 200 old fresh paying false = none := by
  Hint "The last argument records the result of the script check."
  rfl

NewDefinition Bitcoin.move
