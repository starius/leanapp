import Game.Doc.Script

World "Tokens"
Level 1

Title "Data or instruction?"

Introduction "The opcode 2 pushes exactly two bytes. The payload looks like instructions, but only the byte after it can be the next opcode."

open Bitcoin

Statement : readToken 2 [0x52, 0x53, 0x93] = some (⟨2, [82, 83]⟩, [147]) := by
  Hint "Separate the two literal bytes from the untouched suffix."
  rfl

NewDefinition Bitcoin.readToken
