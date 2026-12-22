import Game.Doc.Chain

World "Headers"
Level 1

Title "Decode the mainnet starting target"

Introduction "The notation `0x1d00ffff` writes the **number** nBits in hexadecimal, most significant byte first. The first byte `0x1d` is an exponent, 29 in decimal. The remaining part `0x00ffff` supplies the positive coefficient 65,535. Its sign bit is clear.

`0x1d00ffff` is the nBits of the genesis block. It encodes the easiest target Bitcoin mainnet has used, which corresponds to **difficulty 1**.

For an exponent of at least 3, multiply the coefficient by `256^(exponent - 3)`. The subtraction accounts for the three bytes already used for the coefficient. Smaller exponents shift right. For instance, `0x04000002` gives `2 * 256 = 512`.

`target bits` returns `some value` for a permitted mainnet target and `none` otherwise. Decode the starting field and express its shift in **bits**. In Lean, `^` means exponentiation."

open Bitcoin

Statement : target 0x1d00ffff = some (65535 * 2^208) := by
  Hint "Subtract the three coefficient bytes from 29. How many bits are in the remaining 26 bytes?"
  Hint (hidden := true) "The shift is `26 * 8 = 208` bits. Use `decide` to check the exact integer expression inside `some`."
  Hint (hidden := true) "Enter `decide`."
  decide

NewDefinition Bitcoin.target
