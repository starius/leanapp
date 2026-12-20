import Game.Doc.Transactions

World "Encoding"
Level 1

Title "A length before a script"

Introduction "A Bitcoin spending program, called a **script**, is a list of instruction bytes. Before running it, a reader needs to know exactly where it stops.

`field bs` writes the CompactSize count of the bytes in `bs`, then the bytes themselves. For example, `field [7, 8, 9] = [3, 7, 8, 9]`. The count excludes its own encoding.

Check the program `[0x52, 0x53]` from our payment. In base 16, `0x52` is `5 * 16 + 2 = 82`. Write both bytes in decimal and check the length prefix."

open Bitcoin

Statement : field [0x52, 0x53] = [2, 82, 83] := by
  Hint "The two entries are single bytes, even though each hexadecimal numeral has two digits."
  Hint (hidden := true) "The prefix is 2 and the data bytes are 82 and 83. Check that the writer produces that list."
  Hint (hidden := true) "Enter `rfl`."
  rfl

NewDefinition Bitcoin.field
