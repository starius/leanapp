import Game.Doc.Script

World "Signatures"
Level 2

Title "A matching public key"

Introduction "A public-key-hash spend must match a key and verify a signature. Derive the verification result from success of this template, for any supplied checker."

open Bitcoin

Statement (auth : Auth) (expected : BitVec 160) (msg : Digest) (sig key : Bytes) (ok : keySpend auth expected msg sig key = true) : auth.verify msg sig key = true := by
  Hint "Simplify `keySpend` in the hypothesis. The second part is the verification result."
  simp [keySpend] at ok
  exact ok.2

NewTactic simp

NewDefinition Bitcoin.keySpend
