import Game.Doc.Transactions

World "Transfers"
Level 2

Title "Readable but invalid"

Introduction "Can a transaction have a perfectly definite byte layout and still fail a rule? The example `emptyTx` has version 1, no inputs, no outputs and locktime 0. The version selects a format or rule set. Locktime can restrict when the transaction is usable. Zero sets no such restriction.

`stripped tx` writes the basic form, omitting extra authorization data called witnesses. For this object there are no entries after either count.

| Field | Bytes |
|---|---|
| Version 1 | `[1, 0, 0, 0]` |
| Two zero counts | `[0, 0]` |
| Locktime 0 | `[0, 0, 0, 0]` |

`basicChecks` returns a Boolean, either `true` or `false`. It requires nonempty input and output lists, no repeated outpoint and an output total within the money limit. Prove both the layout and the failure. This is a test of the writer and a few rules, with no claim that a network reader accepts the bytes."

open Bitcoin

Statement : stripped emptyTx = [1,0,0,0,0,0,0,0,0,0] ∧ basicChecks emptyTx = false := by
  Hint (strict := true) "Separate the question about bytes from the question about eligibility."
  Hint (strict := true) (hidden := true) "Use the tactic for a conjunction. The two goals can be checked independently."
  Hint (strict := true) (hidden := true) "Enter `constructor`."
  constructor
  Hint (strict := true) "Count four version bytes, two count bytes and four locktime bytes."
  Hint (strict := true) (hidden := true) "Only the first byte is nonzero. The writer can compute this whole list."
  Hint (strict := true) (hidden := true) "Enter `rfl`."
  rfl
  Hint (strict := true) "The object fails the first requirement because its input list is empty."
  Hint (strict := true) (hidden := true) "Check that the Boolean result reduces to `false`."
  Hint (strict := true) (hidden := true) "Enter `rfl`."
  rfl

NewDefinition Bitcoin.basicChecks Bitcoin.stripped Bitcoin.emptyTx
