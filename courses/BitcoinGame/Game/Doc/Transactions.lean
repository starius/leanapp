import Game.Transactions
import Game.Doc.Wire

/-- The allowed upper bound on a Bitcoin amount is 2,100,000,000,000,000 satoshis. -/
DefinitionDoc Bitcoin.maxMoney as "maxMoney"

/-- A synthetic transaction with one input referring to `old` and one 4,700 satoshi output. -/
DefinitionDoc Bitcoin.payment as "payment"

/-- Check nonempty inputs and outputs, distinct outpoints and the output total. Other requirements are handled separately. -/
DefinitionDoc Bitcoin.basicChecks as "basicChecks"

/-- Prefix a byte string with its CompactSize length. -/
DefinitionDoc Bitcoin.field as "field"

/-- Serialize a transaction, including marker, flag and witnesses when any witness stack is nonempty. -/
DefinitionDoc Bitcoin.wire as "wire"

/-- Apply the supplied double SHA-256 function to the serialization without witnesses. -/
DefinitionDoc Bitcoin.txid as "txid"

/-- Apply the same hash function to the full transaction serialization. -/
DefinitionDoc Bitcoin.wtxid as "wtxid"

/-- A coinbase output must be at least 100 blocks old at the spending height. -/
DefinitionDoc Bitcoin.mature as "mature"

/-- Subtract outputs from inputs after checking that the inputs cover them. -/
DefinitionDoc Bitcoin.fee as "fee"

/-- A one-input transition. Check the source, fresh destination, maturity, authorization and amount before returning an updated view. -/
DefinitionDoc Bitcoin.move as "move"
