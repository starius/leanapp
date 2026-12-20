import Game.Doc.Transactions

World "Encoding"
Level 4

Title "One ID or two?"

Introduction "For a legacy payment the two serializations coincide. Establish equality of the IDs for any supplied hash function."

open Bitcoin

Statement (hash : Hash256) : wtxid hash payment = txid hash payment := by
  Hint "The input has no witness. Reduce the serialization before considering the hash."
  rfl

NewDefinition Bitcoin.txid Bitcoin.wtxid
