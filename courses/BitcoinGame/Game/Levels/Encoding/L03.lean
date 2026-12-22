import Game.Doc.Transactions

World "Encoding"
Level 3

Title "Find the marker"

Introduction "**Segregated Witness**, or **SegWit**, adds a way to carry witness data. If any input has a nonempty witness list, `wire tx` writes a marker byte 0 and a flag byte 1 after the version. The witness lists themselves go after the outputs and before locktime. Otherwise `wire` uses the basic layout.

The marker sits where the input count would be. A valid transaction always has at least one input, so a count of 0 followed by flag 1 can only mean the extended layout.

`withStack items` copies the version-2 payment and sets its only input’s witness to `items`. Think of `[[7]]` as sample bytes for the layout. They need not authorize a payment.

The operation `xs.take n` keeps the first `n` entries. Check just the first six bytes of this example to see where the layout changes."

open Bitcoin

Statement : (wire (withStack [[7]])).take 6 = [2,0,0,0,0,1] := by
  Hint "Version 2 occupies four bytes. The witness list contains one item."
  Hint (hidden := true) "Read the four little-endian version bytes, followed by the marker and flag. The payload 7 comes later."
  Hint (hidden := true) "Enter `rfl`."
  rfl

NewDefinition Bitcoin.wire Bitcoin.withStack
