import Game.Doc.Wire

World "Bytes"
Level 3

Title "Truncated field"

Introduction "Suppose a connection stops halfway through a message. Treating every missing byte as zero could turn damaged data into a plausible number.

Lean uses `Option` for a result that might be missing. `some x` carries a result. `none` means failure. For a two-byte read, `[5, 0]` succeeds with value 5 but `[5]` fails, even though one more zero would have been enough.

Check what happens when `readLE` expects four bytes and receives `[1, 0, 0]`."

open Bitcoin

Statement : readLE 4 [1, 0, 0] = none := by
  Hint "Count the entries, including both actual zeros. Is there a fourth entry?"
  Hint (hidden := true) "There is no pair to return. Reduce the parser to the failure result `none`."
  Hint (hidden := true) "Enter `rfl`."
  rfl
