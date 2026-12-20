import Game.Doc.Wire

World "Bytes"
Level 5

Title "Read after write"

Introduction "A transaction input has a four-byte field called its **sequence number**. Later we will see how it can set a waiting period. For now, the question is where this field ends.

In Lean, `++` joins lists in order. If the number is 513 and the next field starts with 99, then `little 4 513 ++ [99]` gives `[1, 2, 0, 0, 99]`. A four-byte read should return `some (513, [99])`.

Prove this round trip for any 32-bit `seqNo` and any remaining bytes `rest`, even an empty list. The rule `read_little n word tail` says that reading the first `n` bytes after writing `word` recovers both `word` and the untouched suffix `tail`."

open Bitcoin

Statement (seqNo : BitVec 32) (rest : Bytes) : readLE 4 (little 4 seqNo ++ rest) = some (seqNo, rest) := by
  Hint "The writer and reader agree on a width of four bytes. The suffix begins just after them."
  Hint (hidden := true) "Use `exact` with `read_little`. Match its three arguments to the width, the sequence number and the suffix in your goal."
  Hint (hidden := true) "Enter `exact read_little 4 {seqNo} {rest}`."
  exact read_little 4 seqNo rest

Conclusion "The reader knew the width in advance. How does it find the end of a list whose length varies from one payment to another? Next you will read a count from the message itself."

NewTheorem Bitcoin.read_little
