import Game.Doc.Script

World "Signatures"
Level 2

Title "A matching public key"

Introduction "A **pay-to-public-key-hash** output identifies its intended public key by a 20-byte digest. A spender provides a candidate key and a signature. Even when the key matches the digest, the signature must still be valid for this message under that key.

`auth : Auth` supplies two functions. `auth.keyHash key` returns a 160-bit value, written `BitVec 160`. `auth.verify msg sig key` returns a Boolean verdict for the given 32-byte message digest, signature bytes and key bytes.

`keySpend auth expected msg sig key` requires a matching key hash and successful verification. Assume `ok` records success. Prove the second check succeeded even though the checker itself is unknown.

A proof `h` of `P ∧ Q` has two parts: `h.1 : P` and `h.2 : Q`."

open Bitcoin

Statement (auth : Auth) (expected : BitVec 160) (msg : Digest) (sig key : Bytes) (ok : keySpend auth expected msg sig key = true) : auth.verify msg sig key = true := by
  Hint (strict := true) "Success of a Boolean AND means both inputs were true. Expose these two facts inside the hypothesis."
  Hint (strict := true) (hidden := true) "Open `keySpend` with `simp`. Add `at {ok}` to work on the hypothesis instead of the goal."
  Hint (strict := true) (hidden := true) "Enter `simp [keySpend] at {ok}`."
  simp [keySpend] at ok
  Hint (strict := true) "The hypothesis now contains both facts. Its right-hand part is precisely the goal."
  Hint (strict := true) (hidden := true) "For a proof of `P ∧ Q`, the projections `.1` and `.2` extract the first and second parts. Give the second part to `exact`."
  Hint (strict := true) (hidden := true) "Enter `exact {ok}.2`."
  exact ok.2

NewTactic simp

NewDefinition Bitcoin.keySpend Bitcoin.Auth
