import Game.Doc.Script

World "Signatures"
Level 1

Title "Encoding before verification"

Introduction "BIP66 requires strict DER encoding for a nonempty legacy signature. This short byte list cannot contain the two required integers."

open Bitcoin

Statement : strictEncoding [48, 1, 0] = false := by
  Hint "Check the envelope. No public key is needed."
  rfl
