import Game.Doc.Transactions

World "Encoding"
Level 2

Title "Count the items"

Introduction "A **witness** is an input’s list of extra data items. Each item is itself a list of bytes. `witnessBytes stack` first writes the number of items. It then uses `field` to write the length and contents of each one.

For example, `[[7, 8]]` contains one item of length two, so its bytes are `[1, 2, 7, 8]`. What if that item has length zero?

Prove that `[[]]`, a list with one empty item, and `[]`, a list with no items, have different encodings."

open Bitcoin

Statement : witnessBytes [[]] = [1, 0] ∧ witnessBytes [] = [0] := by
  Hint (strict := true) "Count outer items first. Only then count the bytes inside each item."
  Hint (strict := true) (hidden := true) "Split the conjunction into one goal for each list."
  Hint (strict := true) (hidden := true) "Enter `constructor`."
  constructor
  Hint (strict := true) "There is one item. That item contributes a length of zero and no more bytes."
  Hint (strict := true) (hidden := true) "Check that the item count and length appear as `[1, 0]`."
  Hint (strict := true) (hidden := true) "Enter `rfl`."
  rfl
  Hint (strict := true) "There are no items this time. No item length follows the count."
  Hint (strict := true) (hidden := true) "The count alone produces `[0]`. Check the equality."
  Hint (strict := true) (hidden := true) "Enter `rfl`."
  rfl

NewDefinition Bitcoin.witnessBytes
