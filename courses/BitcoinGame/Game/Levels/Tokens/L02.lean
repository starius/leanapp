import Game.Doc.Script

World "Tokens"
Level 2

Title "A truncated push"

Introduction "The instruction `OP_PUSHDATA1` has opcode `0x4c`, or 76. It gets the data length from one **additional** byte. For instance, in `[76, 2, 10, 11]`, the byte 2 announces two bytes of data, both present.

In the goal, the separate opcode is still 76, but the remaining list is `[3, 10, 11]`. Determine how many bytes are available after reading the length. A truncated instruction must give `none`."

open Bitcoin

Statement : readToken 0x4c [3, 10, 11] = none := by
  Hint "The length byte is part of the instruction header. Do not count it toward the three requested data bytes."
  Hint (hidden := true) "Only 10 and 11 remain. Evaluate the reader and check that it reports failure."
  Hint (hidden := true) "Enter `rfl`."
  rfl
