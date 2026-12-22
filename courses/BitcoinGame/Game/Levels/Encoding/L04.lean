import Game.Doc.Transactions

World "Encoding"
Level 4

Title "One ID or two?"

Introduction "A **hash function** gives a fixed-size result, called a **digest**, for a list of bytes. Bitcoin uses the result of applying SHA-256 twice to identify a transaction. Here `hash : Hash256` stands for a supplied function from bytes to a 32-byte digest.

`txid hash tx` hashes the basic bytes from `stripped tx`. The witness identifier `wtxid hash tx` hashes the full bytes from `wire tx`. An input of a later payment always names the earlier transaction by its txid, never by its wtxid.

The input in `payment` has an empty witness list. Prove that its two identifiers agree for **any** supplied hash function. What matters is which bytes enter the function."

open Bitcoin

Statement (hash : Hash256) : wtxid hash payment = txid hash payment := by
  Hint "Without witness data the full writer chooses the basic layout. Both calls receive the same bytes."
  Hint (hidden := true) "The hash itself can stay unknown. Once the two inputs coincide, the two expressions are identical."
  Hint (hidden := true) "Enter `rfl`."
  rfl

NewDefinition Bitcoin.txid Bitcoin.wtxid Bitcoin.Hash256 Bitcoin.Digest
