import Game.Doc.Wire

World "Lengths"
Level 5

Title "Recover the bytes"

Introduction "Suppose a reader reports 258 with `[9]` left over. The original list must have been `[253, 2, 1, 9]`. A longer spelling of 258 would have failed the minimality check.

Now the bytes are unknown. A line such as `h : readCount bs = some (n, tail)` is a hypothesis you may use. Here `bs` is the input, `n` the count and `tail` the unused bytes.

Prove that the input is the shortest encoding joined to that suffix. The rule `canonical` takes the input, count, suffix and a proof of the successful read, in that order."

open Bitcoin

Statement (bs tail : Bytes) (n : UInt64) (h : readCount bs = some (n, tail)) : bs = compact n ++ tail := by
  Hint "The successful reader has already checked the prefix for minimality. Keep the entire suffix."
  Hint (hidden := true) "Use `exact`. The first three arguments identify the read, and `{h}` supplies the evidence it succeeded."
  Hint (hidden := true) "Enter `exact canonical {bs} {n} {tail} {h}`."
  exact canonical bs n tail h

NewTheorem Bitcoin.canonical
