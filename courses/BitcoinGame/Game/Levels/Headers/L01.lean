import Game.Doc.Chain

World "Headers"
Level 1

Title "Decode the mainnet starting target"

Introduction "For a positive compact target with exponent 29, shift the coefficient 65,535 left by 26 bytes. Express that shift in bits."

open Bitcoin

Statement : target 0x1d00ffff = some (65535 * 2^208) := by
  Hint "Each of the 26 bytes contributes eight bits."
  decide

NewDefinition Bitcoin.target
