import Game.Doc.Blocks

World "Commitments"
Level 1

Title "Eighty bytes"

Introduction "A header has four 4-byte fields and two 32-byte digests. Show that its length is fixed for every choice of fields."

open Bitcoin

Statement (h : Header) : (headerBytes h).length = 80 := by
  Hint "Simplify with `headerBytes` and `little_size`."
  simp [headerBytes, little_size]

NewDefinition Bitcoin.headerBytes
