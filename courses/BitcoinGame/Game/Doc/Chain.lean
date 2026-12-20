import Game.Chain
import Game.Doc.Blocks

/-- `extendsTip parentID expected h` requires `h.parent` to match the given parent and `h.bits` to equal the expected compact field. The digest comparison is separate. -/
DefinitionDoc Bitcoin.extendsTip as "extendsTip"

/-- `target bits` decodes an nBits field into `some n` for a positive mainnet target no larger than `2^224 - 1`. It gives `none` for zero, a negative sign or an out-of-range magnitude. -/
DefinitionDoc Bitcoin.target as "target"

/-- `retarget prior elapsed` bounds the elapsed seconds between one quarter and four times two weeks. It scales the prior target by that fraction of two weeks and caps it at the mainnet limit, before compact rounding. -/
DefinitionDoc Bitcoin.retarget as "retarget"

/-- `timeOK median clock stamp` requires `median < stamp` and `stamp ≤ clock + 7200`. The parent median and current node clock are supplied separately. -/
DefinitionDoc Bitcoin.timeOK as "timeOK"

/-- `preferred a b` says that `a` is valid and that if `b` is valid then `b.work ≤ a.work`. It permits a tie without choosing a unique chain. -/
DefinitionDoc Bitcoin.preferred as "preferred"

/-- `enforce30 height id ancestor` selects whether to run an explicit BIP30 overwrite check. It uses two exact block exceptions and a limited shortcut for descendants of the known BIP34 block. -/
DefinitionDoc Bitcoin.enforce30 as "enforce30"

/-- `replayFlags height id` selects Script checks for mainnet history as modeled on Bitcoin Core v28.0. Some flags depend on activation heights and others on exceptions identified by block hash. -/
DefinitionDoc Bitcoin.replayFlags as "replayFlags"

/-- `Within b` is the conjunction of the weight, operation cost, fee and claim bounds in that order. It states a proposition about supplied measurements. You can extract individual bounds with projections. -/
DefinitionDoc Bitcoin.Within as "Within"

/-- `checkBudget b` tests weight, signature-operation cost, fees and the coinbase claim in order. It returns false as soon as one limit fails. -/
DefinitionDoc Bitcoin.checkBudget as "checkBudget"

/-- `meetsTarget bits digest` decodes the target and requires the supplied digest value to be at most that target. Equality passes. The caller separately checks which nBits field to expect. -/
DefinitionDoc Bitcoin.meetsTarget as "meetsTarget"

/-- The initial output view after the genesis block. Looking up any outpoint gives `none`. The genesis coinbase never enters the ordinary spendable set. -/
DefinitionDoc Bitcoin.genesisCoins as "genesisCoins"

/-- For an already validated target `t`, `blockWork t` is the integer quotient `2^256 / (t + 1)`. A chain’s cumulative work adds the credits of its headers. -/
DefinitionDoc Bitcoin.blockWork as "blockWork"

/-- The three fields in `⟨height, work, valid⟩` are tip height, cumulative work and the supplied validity verdict for the whole branch. -/
DefinitionDoc Bitcoin.Candidate as "Candidate"

/-- The known block hash for the first BIP30 exception. It is paired with mainnet height 91,842. -/
DefinitionDoc Bitcoin.repeatA as "repeatA"

/-- The known block hash for the second BIP30 exception. It is paired with mainnet height 91,880. -/
DefinitionDoc Bitcoin.repeatB as "repeatB"

/-- `clockAt height blockTime parentMedian` selects the candidate’s time before mainnet height 419,328 and the parent’s median starting at that height. -/
DefinitionDoc Bitcoin.clockAt as "clockAt"

/-- `deploymentHeight h` reports whether the mainnet height `h` has reached the historical activation of Taproot at 709,632. -/
DefinitionDoc Bitcoin.deploymentHeight as "deploymentHeight"

/-- The recorded hash of the mainnet block at height 692,261 with an exception to the usual Taproot replay flag in Bitcoin Core v28.0. -/
DefinitionDoc Bitcoin.tapException as "tapException"

/-- A record containing base size and total size in bytes, signature-operation cost, fees and coinbase claim in satoshis, and block height. Each is a natural number. -/
DefinitionDoc Bitcoin.Budget as "Budget"

/-- The height-840,000 example. It reaches the weight and operation limits exactly. Its claim is the subsidy of 312,500,000 sats plus 400 sats of fees. -/
DefinitionDoc Bitcoin.edge as "edge"
