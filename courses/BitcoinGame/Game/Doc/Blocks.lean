import Game.Blocks
import Game.Doc.Script

/-- Absolute locktime uses height below 500 million and the selected time reference otherwise. All-final sequences override it. -/
DefinitionDoc Bitcoin.finalAt as "finalAt"

/-- A relative lock counts blocks or 512-second intervals from a coin-specific reference. -/
DefinitionDoc Bitcoin.oldEnough as "oldEnough"

/-- Check that the script requirement and transaction locktime have the same kind, the lock is high enough and the input is nonfinal. -/
DefinitionDoc Bitcoin.checkLock as "checkLock"

/-- Compare a script delay with an input sequence after checking its version, disable bit and units. -/
DefinitionDoc Bitcoin.checkSequence as "checkSequence"

/-- Require exactly one coinbase transaction, at the start of a nonempty block. -/
DefinitionDoc Bitcoin.positioned as "positioned"

/-- Serialize version, parent hash, Merkle root, timestamp, compact target and nonce. -/
DefinitionDoc Bitcoin.headerBytes as "headerBytes"

/-- The mainnet subsidy starts at five billion satoshis and halves every 210,000 blocks, rounding down. -/
DefinitionDoc Bitcoin.subsidy as "subsidy"

/-- Block weight is three times stripped size plus total size. Both sizes include the header. -/
DefinitionDoc Bitcoin.weight as "weight"

/-- Apply our example spends in order at height 200 and return the accumulated fees if every update succeeds. -/
DefinitionDoc Bitcoin.feesOf as "feesOf"
