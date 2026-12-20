import Game.Doc.Wire

World "Bytes"
Level 5

Title "Read after write"

Introduction "A round trip must preserve the next field for every possible suffix. Prove this for a four-byte sequence field."

open Bitcoin

Statement (seqNo : BitVec 32) (rest : Bytes) : readLE 4 (little 4 seqNo ++ rest) = some (seqNo, rest) := by
  Hint "Use `read_little` with the width, word and suffix."
  exact read_little 4 seqNo rest

Conclusion "Fixed widths determine where to stop. A list of transaction inputs needs a count instead."

NewTheorem Bitcoin.read_little
