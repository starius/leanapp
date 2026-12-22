import Game.Doc.Script

World "Spending"
Level 3

Title "Two version-zero programs"

Introduction "With SegWit active, an output script is a **witness program** if it has exactly two parts. First comes a version opcode: `OP_0` for version 0, or `OP_1` through `OP_16` for versions 1–16. Then comes one push of 2 to 40 bytes, whose opcode is that length. The pushed bytes are the **payload**. For version 0 the payload is a digest that identifies the key or script the spender must supply. Its length counts bytes, independent of the number of items in the witness.

`route taprootActive nested version size` chooses which checks to run after recognizing such a program. The first two arguments tell us whether the newer Taproot rules (introduced in the next level) are active and whether the program is wrapped in P2SH. We begin with direct outputs, so `nested` is false.

For version 0, 20 bytes select a public-key hash (`.keyHash`) and 32 select a script hash (`.scriptHash`). Other payload sizes are invalid (`.invalidV0`). Verify both recognized sizes and the nearby size 21."

open Bitcoin

Statement : route true false 0 20 = .keyHash ∧ route true false 0 32 = .scriptHash ∧ route true false 0 21 = .invalidV0 := by
  Hint (strict := true) "Hold the version fixed at zero. In this row of the rules, the length alone distinguishes the three outcomes."
  Hint (strict := true) (hidden := true) "Separate the 20-byte comparison from the two remaining checks."
  Hint (strict := true) (hidden := true) "Enter `constructor`."
  constructor
  Hint (strict := true) "A 20-byte digest is 160 bits. Version zero treats it as the hash of a public key."
  Hint (strict := true) (hidden := true) "Check the concrete route for a 20-byte program."
  Hint (strict := true) (hidden := true) "Enter `decide`."
  decide
  Hint (strict := true) "Two comparisons remain. One uses exactly 32 bytes and the other uses 21."
  Hint (strict := true) (hidden := true) "Separate the script-hash case from the invalid-size case."
  Hint (strict := true) (hidden := true) "Enter `constructor`."
  constructor
  Hint (strict := true) "Version zero assigns the 32-byte digest to a script."
  Hint (strict := true) (hidden := true) "Check that the result selects `.scriptHash`."
  Hint (strict := true) (hidden := true) "Enter `decide`."
  decide
  Hint (strict := true) "A 21-byte version-zero payload matches neither of the two sizes."
  Hint (strict := true) (hidden := true) "Check the invalid result. The reader cannot round a program length to a nearby supported size."
  Hint (strict := true) (hidden := true) "Enter `decide`."
  decide

NewDefinition Bitcoin.route
