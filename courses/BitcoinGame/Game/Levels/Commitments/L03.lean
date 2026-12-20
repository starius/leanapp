import Game.Doc.Blocks

World "Commitments"
Level 3

Title "Record the height"

Introduction "From mainnet height 227,931 the coinbase input script must begin with a minimal push of the block height. Verify the length and little-endian payload."

open Bitcoin

Statement : heightPrefix 227931 = [3, 91, 122, 3] := by
  Hint "The first 3 gives the number of bytes in the height. Use `decide +kernel`."
  decide +kernel
