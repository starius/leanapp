import Game.Doc.Script

World "Spending"
Level 2

Title "A script inside a script"

Introduction "Under P2SH the input must be push-only, the redeem script must match its hash and the inner check must pass. Show that a matching hash alone is insufficient."

open Bitcoin

Statement : scriptHashGates true true false = false := by
  Hint "The three gates are joined by logical AND."
  rfl
