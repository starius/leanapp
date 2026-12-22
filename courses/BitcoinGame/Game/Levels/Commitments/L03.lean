import Game.Doc.Blocks

World "Commitments"
Level 3

Title "Record the height"

Introduction "From mainnet height 227,931, BIP34 requires the coinbase input script to begin by pushing the block height in its shortest Script number form. This records the height in the transaction itself.

`heightPrefix h` builds that first instruction. For height 513, the two data bytes are `[1, 2]` and the push is `[2, 1, 2]`. Its first byte is an opcode giving the payload length.

For a positive height, write its bytes in little-endian order without unnecessary zeros. The top bit of the last byte is reserved for the sign. If it is set, append `0x00` to preserve the magnitude. For example, `[128]` alone represents negative zero, so 128 is written `[128, 0]`.

For the activation height, `227931 = 91 + 122 * 256 + 3 * 65536`. The last data byte has its sign bit clear, so it needs no extra zero byte. Verify the complete push including the opcode. The input script of `rewardTx` from the previous level begins with exactly this push."

open Bitcoin

Statement : heightPrefix 227931 = [3, 91, 122, 3] := by
  Hint "There are three data bytes. The first 3 in the answer is a length, the last 3 contributes to the height."
  Hint (hidden := true) "Use `decide +kernel` for the combination of number encoding and push construction."
  Hint (hidden := true) "Enter `decide +kernel`."
  decide +kernel

NewDefinition Bitcoin.heightPrefix
