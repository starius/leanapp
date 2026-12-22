import Game.Doc.Script

World "Signatures"
Level 1

Title "Encoding before verification"

Introduction "Legacy Bitcoin signatures use an encoding called **DER** for a pair of integers, followed by a **sighash type** byte. That byte selects which parts of the transaction the signature covers, for example `SIGHASH_ALL = 1` for all inputs and outputs. Under BIP66, a nonempty signature presented to this check must follow the strict format.

A minimal layout needs a sequence tag and length, then two integer tags, lengths and values, and finally the sighash type byte. That takes at least nine bytes. The first tag is decimal 48, or `0x30`.

`strictEncoding bytes` tests this envelope. Show that `[48, 1, 0]` fails even though it starts with the right tag. The empty-signature special case is outside this example."

open Bitcoin

Statement : strictEncoding [48, 1, 0] = false := by
  Hint "Count the available bytes. Can this list hold two tagged integers and a final sighash type byte?"
  Hint (hidden := true) "Three bytes fail the minimum length check. Evaluate the format predicate directly."
  Hint (hidden := true) "Enter `rfl`."
  rfl

NewDefinition Bitcoin.strictEncoding
