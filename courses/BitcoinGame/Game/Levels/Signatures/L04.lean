import Game.Doc.Script

World "Signatures"
Level 4

Title "The Taproot message"

Introduction "For a default key-path signature without an annex, count two prefix bytes, version and locktime, five 32-byte digests, a spend type and an input index. Check the byte count before the tagged hash."

open Bitcoin

Statement : (tapMessage ⟨2,0,1,2,3,4,5,0⟩).length = 175 := by
  Hint "Count the epoch byte as well as the hash type."
  simp [tapMessage, little_size]

Conclusion "The Taproot digest inputs include the amounts and locking scripts of all spent outputs in this mode. Other signature modes select different fields."

NewDefinition Bitcoin.tapMessage
