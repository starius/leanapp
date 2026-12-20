import Game.Doc.Script

World "Tokens"
Level 2

Title "A truncated push"

Introduction "The opcode `0x4c` reads a one-byte length. The length says three. How many bytes are actually available?"

open Bitcoin

Statement : readToken 0x4c [3, 10, 11] = none := by
  Hint "Only 10 and 11 remain as data."
  rfl
