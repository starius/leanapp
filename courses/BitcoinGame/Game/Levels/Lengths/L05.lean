import Game.Doc.Wire

World "Lengths"
Level 5

Title "Recover the bytes"

Introduction "A successful read returns a count and a suffix. Reconstruct the entire input even when you do not know its length."

open Bitcoin

Statement (bs tail : Bytes) (n : UInt64) (h : readCount bs = some (n, tail)) : bs = compact n ++ tail := by
  Hint "Pass the input, count, tail and successful parse to `canonical`."
  exact canonical bs n tail h

NewTheorem Bitcoin.canonical
