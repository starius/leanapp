import Game.Doc.Blocks

World "Commitments"
Level 1

Title "Eighty bytes"

Introduction "Every serialized header has the same six fields in the same order. `h : Header` names one such record and `headerBytes h` writes it in that order.

| Field | Bytes |
|---|---|
| Version | 4 |
| Previous block hash | 32 |
| Merkle root | 32 |
| Timestamp | 4 |
| Encoded target, called nBits | 4 |
| Nonce, a number miners vary while searching for a valid header | 4 |

The target sets an upper bound on the header’s digest. We will check that bound later. For now, prove that `4 + 32 + 32 + 4 + 4 + 4 = 80` bytes are written for any header. No field value is known."

open Bitcoin

Statement (h : Header) : (headerBytes h).length = 80 := by
  Hint "Adding the field widths is enough. The lengths of two lists add when they are joined with `++`."
  Hint (hidden := true) "Use `simp` with the writer `headerBytes` and the rule `little_size`. That replaces each serialized field by its width."
  Hint (hidden := true) "Enter `simp [headerBytes, little_size]`."
  simp [headerBytes, little_size]

NewDefinition Bitcoin.headerBytes Bitcoin.Header
