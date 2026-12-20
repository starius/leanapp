import Game.Doc.Blocks

World "Clocks"
Level 5

Title "Two script requirements"

Introduction "CLTV checks a transaction lock. CSV checks a sequence delay. Verify that a height requirement cannot be met with a time lock or a time-based sequence."

open Bitcoin

Statement : checkLock 200 600000000 1 = false ∧ checkSequence 3 2 0x400003 = false := by
  Hint "Compare the units before the magnitudes."
  decide

NewDefinition Bitcoin.checkLock Bitcoin.checkSequence
