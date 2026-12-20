import Game.Doc.Script

World "Signatures"
Level 3

Title "The spent amount"

Introduction "Unlike legacy signing, the version-zero witness message includes the spent amount. In this BIP143 layout the first 106 bytes end after the script code. Read the next eight."

open Bitcoin

Statement : ((witnessMessage (v0Example 5000)).drop 106).take 8 = [136,19,0,0,0,0,0,0] := by
  Hint "Write 5,000 as units and groups of 256, low byte first."
  rfl

NewDefinition Bitcoin.witnessMessage
