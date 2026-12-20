import Game.Blocks
import Game.Doc.Script

/-- `finalAt height clock lock sequences` accepts a zero lock, a lock strictly below its reference, or a transaction with every sequence final. Locks below 500,000,000 use height. The rest use the supplied time. -/
DefinitionDoc Bitcoin.finalAt as "finalAt"

/-- `oldEnough active version sequence birth priorMTP height parentMTP` checks an input’s relative delay. In an enabled version-2 spend, the low 16 bits count blocks from birth or units of 512 seconds from the median just before birth. Bit 22 selects time, and bit 31 disables the delay. -/
DefinitionDoc Bitcoin.oldEnough as "oldEnough"

/-- `checkLock required lock sequence` compares a nonnegative CLTV requirement with a transaction lock. The types must agree, the lock must be high enough and the input sequence must be nonfinal. -/
DefinitionDoc Bitcoin.checkLock as "checkLock"

/-- `checkSequence required version sequence` compares a parsed CSV requirement to an input sequence. An enabled requirement needs version 2 or later, an enabled sequence, matching units and sufficient delay. A disabled requirement imposes no delay here. -/
DefinitionDoc Bitcoin.checkSequence as "checkSequence"

/-- `positioned txs` requires the first transaction to be a coinbase and every later one to be ordinary. The empty list fails. -/
DefinitionDoc Bitcoin.positioned as "positioned"

/-- `headerBytes h` serializes the six fields of a header in order, using the little-endian representation for each word. The total is always 80 bytes. -/
DefinitionDoc Bitcoin.headerBytes as "headerBytes"

/-- `subsidy height` starts at five billion sats on mainnet and halves every 210,000 blocks, rounding down. It excludes fees. -/
DefinitionDoc Bitcoin.subsidy as "subsidy"

/-- `weight base total = 3 * base + total`. Both sizes include the header. Bytes in the base count four times overall. Additional witness bytes count once. -/
DefinitionDoc Bitcoin.weight as "weight"

/-- `feesOf spends` starts at height 200 with our single original coin. It applies the ordinary spends in list order and returns `some totalFees` only if each step succeeds. -/
DefinitionDoc Bitcoin.feesOf as "feesOf"

/-- A record of the block version, parent hash, Merkle root, timestamp, compact target and nonce. The two digests are 32 bytes each. The other four fields are 4 bytes each. -/
DefinitionDoc Bitcoin.Header as "Header"

/-- A coinbase example. Its only input refers to the null outpoint, with a zero ID and maximum 32-bit index. This distinguishes its shape from an ordinary payment. -/
DefinitionDoc Bitcoin.rewardTx as "rewardTx"

/-- `heightPrefix h` is the initial script instruction required to push height `h` under BIP34. It uses a minimal Script number, including the special small-integer opcodes where applicable. -/
DefinitionDoc Bitcoin.heightPrefix as "heightPrefix"

/-- `rootOfThree pair a b c` pairs adjacent leaves in order, pairing `c` with itself. It combines the two resulting parent digests with the supplied function `pair`. -/
DefinitionDoc Bitcoin.rootOfThree as "rootOfThree"

/-- `witnessGate active hasWitness comparison reserved` checks for the required commitment and one 32-byte reserved item. `none` denotes no commitment. `some verdict` carries the result of an external comparison with the selected commitment. -/
DefinitionDoc Bitcoin.witnessGate as "witnessGate"

/-- An ordinary spend from `⟨42, 0⟩` to `⟨107, 0⟩`. Its legacy scripts pass. The new output is worth 4,700 sats, leaving 300 sats in fees. -/
DefinitionDoc Bitcoin.firstSpend as "firstSpend"

/-- A second authorized example uses the new 4,700-sat output and creates `⟨108, 0⟩` worth 4,600 sats. Its input exists only after the first spend. -/
DefinitionDoc Bitcoin.secondSpend as "secondSpend"

/-- `sigCost legacy p2sh witness` is four times the sum of the first two counts plus the witness cost once. This takes the measured quantities as inputs. -/
DefinitionDoc Bitcoin.sigCost as "sigCost"
