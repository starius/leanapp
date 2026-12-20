import Game.Doc.Transactions

World "Encoding"
Level 5

Title "Change only the witness"

Introduction "The transaction ID excludes witness data. Compare two arbitrary witness stacks on the same body."

open Bitcoin

Statement (hash : Hash256) (a b : List Bytes) : txid hash (withStack a) = txid hash (withStack b) := by
  Hint "Both sides apply the same function to identical stripped bytes."
  rfl

Conclusion "Different witness bytes change the full serialization. Determinism alone does not prove that different messages have different hashes."
