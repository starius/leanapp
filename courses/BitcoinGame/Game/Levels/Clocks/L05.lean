import Game.Doc.Blocks

World "Clocks"
Level 5

Title "Two script requirements"

Introduction "Two Script instructions let the old output constrain the spending transaction. Each compares a number in the script with a field of the spending transaction. The script’s number must be nonnegative, and both values must use the same unit.

- **CHECKLOCKTIMEVERIFY** (CLTV, BIP65) uses `checkLock required lock sequence`. It requires the same kind of absolute lock, a high enough value and a nonfinal input.
- **CHECKSEQUENCEVERIFY** (CSV, BIP112) uses `checkSequence required version sequence`. For an enabled delay it checks the version, disable bit, units and size of the relative lock.

Here the script asks for height 200 or a delay of three blocks, respectively. For CLTV the transaction’s locktime is the timestamp 600,000,000. For CSV the input’s sequence is `0x400003`, three units of 512 seconds. Explain why both fail despite the large numbers."

open Bitcoin

Statement : checkLock 200 600000000 1 = false ∧ checkSequence 3 2 0x400003 = false := by
  Hint (strict := true) "Before comparing magnitudes, decide what each number measures."
  Hint (strict := true) (hidden := true) "Separate the absolute comparison from the relative one."
  Hint (strict := true) (hidden := true) "Enter `constructor`."
  constructor
  Hint (strict := true) "The requirement 200 denotes a height. The proposed transaction lock denotes a time."
  Hint (strict := true) (hidden := true) "Check the CLTV model with these mismatched kinds."
  Hint (strict := true) (hidden := true) "Enter `decide`."
  decide
  Hint (strict := true) "The low bits say three, but bit 22 switches from blocks to time units."
  Hint (strict := true) (hidden := true) "Check that the CSV model rejects the mismatched units."
  Hint (strict := true) (hidden := true) "Enter `decide`."
  decide

Conclusion "A script can require that the transaction carry a suitable lock. Whether a particular block is late enough still depends on its height and the appropriate clock."

NewDefinition Bitcoin.checkLock Bitcoin.checkSequence
