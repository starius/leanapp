import Game.Doc.Blocks

World "Commitments"
Level 3

Title "Record the height"

Introduction "From mainnet height 227,931, BIP34 requires the coinbase input script to begin by pushing the block height in its shortest Script number form. This records the height in the transaction itself.

`heightPrefix h` builds that first instruction. For height 513, the two data bytes are `[1, 2]` and the push is `[2, 1, 2]`. Its first byte is an opcode giving the payload length.

For the activation height, `227931 = 91 + 122 * 256 + 3 * 65536`. The last data byte has its sign bit clear, so it needs no extra zero byte. Verify the complete push including the opcode."

open Bitcoin

Statement : heightPrefix 227931 = [3, 91, 122, 3] := by
  Hint "There are three data bytes. The first 3 in the answer is a length, the last 3 contributes to the height."
  Hint (hidden := true) "Use `decide +kernel` for the combination of number encoding and push construction."
  Hint (hidden := true) "Enter `decide +kernel`."
  decide +kernel

NewDefinition Bitcoin.heightPrefix
