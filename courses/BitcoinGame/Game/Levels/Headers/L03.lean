import Game.Doc.Chain

World "Headers"
Level 3

Title "The boundary counts"

Introduction "With a permitted target, the digest check is **inclusive**. `meetsTarget bits digest` decodes nBits and compares the supplied 32-byte digest, interpreted numerically, with the target. It returns false if the target itself is invalid. Bitcoin reads the 32 digest bytes as a little-endian number, as in the Bytes world. This is why block hashes are usually displayed byte-reversed, with the leading zeros first.

The field `0x03010000` has exponent 3, so its coefficient `0x010000` needs no shift. That is `256 * 256 = 65536`.

Compare digest values 65,536 and 65,537. One is right on the boundary and the other exceeds it by one."

open Bitcoin

Statement : meetsTarget 0x03010000 65536 = true ∧ meetsTarget 0x03010000 65537 = false := by
  Hint "The test is `digest ≤ target`, so equality is allowed."
  Hint (hidden := true) "The two comparisons use the very same field. A single `decide` can check both Boolean results."
  Hint (hidden := true) "Enter `decide`."
  decide

NewDefinition Bitcoin.meetsTarget
