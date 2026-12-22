import Game.Doc.Script

World "Signatures"
Level 4

Title "The Taproot message"

Introduction "For the default Taproot key path without an annex, `tapMessage` builds the input to a **tagged hash**, a hash labeled for this specific purpose. Count the bytes before that hash is applied.

The brackets `⟨2,0,1,2,3,4,5,0⟩` fill the fields of a record in order. Values 1 through 5 stand in for **five full 32-byte digests**, even though the numerals are small.

| Contents | Bytes |
|---|---|
| Epoch 0 and sighash type 0 (`SIGHASH_DEFAULT`) | 1 + 1 |
| Version 2 and locktime 0 | 4 + 4 |
| Outpoints, amounts, scripts, sequences, outputs | 5 × 32 |
| Spend type for this path | 1 |
| Input index 0 | 4 |

The epoch byte identifies the signing format. The index selects the input being signed. Verify the total length of 175 using the fixed-width rule. You can count fields without expanding their individual bytes."

open Bitcoin

Statement : (tapMessage ⟨2,0,1,2,3,4,5,0⟩).length = 175 := by
  Hint "Start with the two leading bytes, even though they are both zero. The five digest fields contribute 160 more bytes."
  Hint (hidden := true) "Use `simp` with the layout `tapMessage` and the width theorem `little_size`. That counts the pieces of each concatenation without materializing the list."
  Hint (hidden := true) "Enter `simp [tapMessage, little_size]`."
  simp [tapMessage, little_size]

Conclusion "This default message includes digests of the amounts and locking scripts of all spent outputs. Other sighash types select different fields. A correct signature still leaves the question of when the spend may be included."

NewDefinition Bitcoin.tapMessage
