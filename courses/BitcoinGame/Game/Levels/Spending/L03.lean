import Game.Doc.Script

World "Spending"
Level 3

Title "Two version-zero programs"

Introduction "With witness rules active, 20 bytes select a public-key hash and 32 select a script hash. Other version-zero program sizes fail."

open Bitcoin

Statement : route true false 0 20 = .keyHash ∧ route true false 0 32 = .scriptHash ∧ route true false 0 21 = .invalidV0 := by
  Hint "Classify each size with the same version and flags."
  decide

NewDefinition Bitcoin.route
