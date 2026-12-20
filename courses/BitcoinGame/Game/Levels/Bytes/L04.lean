import Game.Doc.Wire

World "Bytes"
Level 4

Title "Fixed width"

Introduction "A payment records an amount in an eight-byte field. Even the amount 1 needs the full field, with seven zero bytes after the first. Otherwise the reader would take bytes from the next field.

A **word** is a fixed number of bits. `amount : BitVec 64` says that `amount` is any 64-bit word. Eight bits per byte gives `8 * 8 = 64`. The expression `xs.length` counts entries in the list `xs`.

Prove that the list has length eight **for every amount**. The rule `little_size n word` proves that writing a word of `8 * n` bits gives exactly `n` bytes. For example, `little_size 2 x` applies to a 16-bit word `x`."

open Bitcoin

Statement (amount : BitVec 64) : (little 8 amount).length = 8 := by
  Hint "The number of bytes depends on the width alone. You do not need to choose an amount."
  Hint (hidden := true) "The tactic `exact` supplies a proof that already matches the goal. Give `little_size` the byte count first, then the word called `{amount}`."
  Hint (hidden := true) "Enter `exact little_size 8 {amount}`."
  exact little_size 8 amount

NewTactic exact

NewTheorem Bitcoin.little_size
