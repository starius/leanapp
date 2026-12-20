import Game.Doc.Wire

World "Bytes"
Level 1

Title "Low byte first"

Introduction "How can a message store **500** when one byte can hold at most **255**?

A bit is 0 or 1. A byte groups eight bits, so it has `2^8 = 256` possible values, from 0 through 255. Use bytes like digits in base 256. Where decimal has ones and tens, this system has ones and groups of 256.

In `little width value`, the first argument is the **number of bytes**. The second is the number to write. **Little-endian** means sending the least significant byte first, starting with the ones. For example, `little 2 7` gives `[7, 0]`. The width is still two.

For 500, one group of 256 leaves 244. So `500 = 1 * 256 + 244`.

| Sent | Weight | Byte | Adds |
|---|---|---|---|
| First (low) | 1 | 244 | 244 |
| Second (high) | 256 | 1 | 256 |

Hexadecimal writes numbers in base 16, with digits A to F for 10 to 15. The prefix `0x` marks that notation. We write 500 as `0x01F4`, most significant part on the left. We **send** `[0xF4, 0x01]`, the same list as `[244, 1]`.

**Your task** is to verify the list produced by `little 2 500`. Lean shows the claim after `⊢`. Enter a proof command, called a tactic, to establish it."

open Bitcoin

Statement : little 2 500 = [244, 1] := by
  Hint "Which part counts ones? The first byte carries the remainder after division by 256."
  Hint (hidden := true) "Lean can evaluate the left side. The tactic `rfl` proves an equality when both sides compute to the same thing."
  Hint (hidden := true) "Enter `rfl`."
  rfl

Conclusion "The two entries add up to 500 only after you apply their weights. Swapping them would give `1 + 244 * 256`, a different value."

NewTactic rfl

NewDefinition Bitcoin.little
