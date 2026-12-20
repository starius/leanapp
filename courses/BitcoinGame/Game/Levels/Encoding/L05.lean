import Game.Doc.Transactions

World "Encoding"
Level 5

Title "Change only the witness"

Introduction "What happens if we replace the witness? The expression `a : List Bytes` means a list of byte strings. `withStack a` and `withStack b` can have completely different witnesses while keeping every other field of `payment` fixed.

Prove that their **txids** agree. For example, changing `[]` to `[[7]]` adds a marker and flag to the full message, yet the basic message still has exactly the same bytes.

This exercise says nothing about whether either witness is acceptable or whether their witness identifiers coincide."

open Bitcoin

Statement (hash : Hash256) (a b : List Bytes) : txid hash (withStack a) = txid hash (withStack b) := by
  Hint "Look at the serialization that `txid` uses. Where would it read a witness?"
  Hint (hidden := true) "The basic writer ignores the modified field. Reducing the definitions leaves the very same function call on both sides."
  Hint (hidden := true) "Enter `rfl`."
  rfl

Conclusion "An outpoint identifies an output by the transaction’s basic ID and an index. Next you will see why knowing that name alone cannot tell you whether the output is available."
