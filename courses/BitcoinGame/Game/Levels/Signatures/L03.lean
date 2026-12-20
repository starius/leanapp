import Game.Doc.Script

World "Signatures"
Level 3

Title "The spent amount"

Introduction "BIP143 specifies a signature message for witness version 0. In the mode used here, the message includes the amount of the earlier output being spent. The legacy message omits that amount.

`v0Example 5000` supplies a test input worth 5,000 sats. `witnessMessage` serializes its signing fields. Here is the prefix before the amount.

| Field | Bytes |
|---|---|
| Version | 4 |
| Digests of outpoints and sequences | 32 + 32 |
| Current outpoint | 32 + 4 |
| Script length and one script byte | 1 + 1 |
| Total | 106 |

The script used for signing is called the script code. In this example the mode covers all outputs and the digests are supplied. `.drop 106` skips that prefix and `.take 8` keeps just the amount. Verify its little-endian bytes."

open Bitcoin

Statement : ((witnessMessage (v0Example 5000)).drop 106).take 8 = [136,19,0,0,0,0,0,0] := by
  Hint "There are 19 full groups of 256 in 5,000. The remaining 136 goes in the first byte."
  Hint (hidden := true) "The two low bytes are 136 and 19. The remaining six are zero. Check the extracted list by computation."
  Hint (hidden := true) "Enter `rfl`."
  rfl

NewDefinition Bitcoin.witnessMessage Bitcoin.v0Example
