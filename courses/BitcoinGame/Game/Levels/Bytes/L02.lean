import Game.Doc.Wire

World "Bytes"
Level 2

Title "A byte left over"

Introduction "A receiver needs to know where the next field begins. A **parser** reads part of a message and reports what it found. `readLE width bytes` reads exactly the given width in little-endian order. LE stands for little-endian.

A successful result looks like `some (value, rest)`. Parentheses pair the decoded number with the list of bytes left over. For example, `readLE 2 [7, 1, 8, 9]` returns `some (263, [8, 9])` because `7 + 1 * 256 = 263`.

Now read two bytes of `[1, 2, 99]`. Verify both the decoded number and the remaining list. This answers the question from the start of the world: Bitcoin reads `[1, 2]` as 513."

open Bitcoin

Statement : readLE 2 [1, 2, 99] = some (513, [99]) := by
  Hint "Stop after the second byte. The 99 belongs to the next field."
  Hint (hidden := true) "The number is `1 + 2 * 256`. Both the pair and its `some` wrapper can be checked by computation."
  Hint (hidden := true) "Enter `rfl`."
  rfl

NewDefinition Bitcoin.readLE Bitcoin.Bytes
