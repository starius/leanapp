import Game.Transactions
import Game.Doc.Wire

/-- The amount check uses `maxMoney = 21000000 * 100000000` satoshis as an inclusive upper bound. Check both individual values and the sum of the outputs. -/
DefinitionDoc Bitcoin.maxMoney as "maxMoney"

/-- `payment` is a fictional version-2 transaction spending `⟨42, 0⟩`. Its only new output is 4,700 sats. Its witness list is empty and locktime is zero. -/
DefinitionDoc Bitcoin.payment as "payment"

/-- `basicChecks tx` requires inputs and outputs, distinct input outpoints and a total output amount at most `maxMoney`. It omits size, coinbase, authorization and chain-context rules. -/
DefinitionDoc Bitcoin.basicChecks as "basicChecks"

/-- `field bs` writes a CompactSize byte count followed by `bs`. An empty field still has a count byte, so `field [] = [0]`. -/
DefinitionDoc Bitcoin.field as "field"

/-- `wire tx` uses the basic form if every witness list is empty. Otherwise it inserts `[0, 1]` after the version and writes one witness list per input between the outputs and locktime. -/
DefinitionDoc Bitcoin.wire as "wire"

/-- `txid hash tx` applies the supplied double SHA-256 function to `stripped tx`. This is the identifier used to name an earlier output. -/
DefinitionDoc Bitcoin.txid as "txid"

/-- `wtxid hash tx` applies the same function to `wire tx`. With no witness data this is the same byte list used for `txid`. -/
DefinitionDoc Bitcoin.wtxid as "wtxid"

/-- `mature coin height` checks coinbase maturity at a proposed spending height. A coinbase born at `b` first passes at `b + 100`. Ordinary coins pass this test immediately. -/
DefinitionDoc Bitcoin.mature as "mature"

/-- `fee available sent` subtracts the output total from the input total. Establish `sent ≤ available` first because natural-number subtraction stops at zero. -/
DefinitionDoc Bitcoin.fee as "fee"

/-- `move view height src dst out authorized` looks up a coin, checks its age, permission and value, then removes `src` and installs `out` at the fresh destination `dst`. Returns `some newView` or `none`. -/
DefinitionDoc Bitcoin.move as "move"

/-- An identifier for one output. The fields in `⟨txid, index⟩` are a 32-byte transaction digest and a 32-bit index starting at zero. -/
DefinitionDoc Bitcoin.Outpoint as "Outpoint"

/-- A coin stores its value in satoshis, the height when it appeared, whether it came from a coinbase and the script required to spend it. -/
DefinitionDoc Bitcoin.Coin as "Coin"

/-- A 256-bit value, or 32 bytes. For small sample IDs, the high bytes are zero. In serialized fields the low bytes come first. -/
DefinitionDoc Bitcoin.Digest as "Digest"

/-- A supplied function `Bytes → Digest`. Bitcoin transaction IDs use SHA-256 twice. The examples compare inputs and require no claim about the hash function’s security. -/
DefinitionDoc Bitcoin.Hash256 as "Hash256"

/-- `prevouts tx` lists the outpoints referenced by the inputs in order. An outpoint pairs a transaction ID with the output index, starting at zero. -/
DefinitionDoc Bitcoin.prevouts as "prevouts"

/-- `stripped tx` orders the version, counted inputs, counted outputs and locktime. It omits all witness fields even when present. -/
DefinitionDoc Bitcoin.stripped as "stripped"

/-- A version-1 object with no inputs or outputs and locktime zero. Its basic serialization illustrates why writing bytes does not imply validity. -/
DefinitionDoc Bitcoin.emptyTx as "emptyTx"

/-- `doubled` repeats the sole input of `payment`. Both entries refer to `⟨42, 0⟩`. -/
DefinitionDoc Bitcoin.doubled as "doubled"

/-- `witnessBytes items` writes the item count, followed by each item as a length-prefixed byte string. For example, `witnessBytes [[4]] = [1, 1, 4]`. -/
DefinitionDoc Bitcoin.witnessBytes as "witnessBytes"

/-- `withStack items` gives the input of `payment` the witness list `items`. This models a change to the layout without checking the spend. -/
DefinitionDoc Bitcoin.withStack as "withStack"

/-- A 5,000-sat coinbase output born at height 100. Its script adds the top two numbers and tests equality with 5. -/
DefinitionDoc Bitcoin.original as "original"

/-- `outputTotal tx` adds the amounts of all outputs as natural numbers. The sum cannot wrap around at a machine word boundary. -/
DefinitionDoc Bitcoin.outputTotal as "outputTotal"

/-- The starting view. Only the lookup `before old` succeeds, returning `some original`. -/
DefinitionDoc Bitcoin.before as "before"

/-- The outpoint `⟨42, 0⟩`, the first output of fictional transaction 42. -/
DefinitionDoc Bitcoin.old as "old"

/-- The new outpoint `⟨107, 0⟩`. Its identifier is a stand-in for the ID of the new payment. -/
DefinitionDoc Bitcoin.fresh as "fresh"

/-- The new output for 4,700 sats. Its example script simply pushes true and would give no protection for real funds. -/
DefinitionDoc Bitcoin.paying as "paying"

/-- The optional result of `move before 200 old fresh paying true`. Use `.bind` to perform a lookup only if the update succeeded. -/
DefinitionDoc Bitcoin.after as "after"
