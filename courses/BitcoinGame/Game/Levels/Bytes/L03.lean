import Game.Doc.Wire

World "Bytes"
Level 3

Title "Truncated field"

Introduction "Reading four bytes from a three-byte message must fail. Missing bytes cannot silently become zeros."

open Bitcoin

Statement : readLE 4 [1, 0, 0] = none := by
  Hint "Reduce the read on the short list."
  rfl
