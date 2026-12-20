import Game.Doc.Chain

World "History"
Level 1

Title "An exception has an identity"

Introduction "BIP30 protects existing unspent outputs from being overwritten. Two historical exceptions are identified by both height and block hash. Compare the first with another block at the same height."

open Bitcoin

Statement : enforce30 91842 repeatA false = false ∧ enforce30 91842 repeatB false = true := by
  Hint "The second exception belongs to height 91,880."
  decide

NewDefinition Bitcoin.enforce30
