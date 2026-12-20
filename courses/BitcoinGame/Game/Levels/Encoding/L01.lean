import Game.Doc.Transactions

World "Encoding"
Level 1

Title "A length before a script"

Introduction "The bytes `0x52` and `0x53` push small integers. For now the serializer only measures and copies them."

open Bitcoin

Statement : field [0x52, 0x53] = [2, 82, 83] := by
  Hint "The two program bytes are 82 and 83 in decimal."
  rfl

NewDefinition Bitcoin.field
