import Game.Chain
import Game.Doc.Blocks

/-- Compare the parent digest and the expected compact target field with those stored in the candidate header. -/
DefinitionDoc Bitcoin.extendsTip as "extendsTip"

/-- Decode a compact mainnet target, rejecting negative, zero and out-of-range values. -/
DefinitionDoc Bitcoin.target as "target"

/-- Scale the prior target by bounded elapsed time divided by two weeks, then cap it at the mainnet limit. Compact rounding comes later. -/
DefinitionDoc Bitcoin.retarget as "retarget"

/-- Require a timestamp above the parent median and no more than two hours ahead of the supplied clock. -/
DefinitionDoc Bitcoin.timeOK as "timeOK"

/-- Among two candidates, a preferred one is valid and has at least the work of any valid rival. -/
DefinitionDoc Bitcoin.preferred as "preferred"

/-- Select the mainnet duplicate-transaction overwrite check using height, block identity and ancestry. -/
DefinitionDoc Bitcoin.enforce30 as "enforce30"

/-- Select mainnet script flags for historical replay under Bitcoin Core v28.0. -/
DefinitionDoc Bitcoin.replayFlags as "replayFlags"

/-- The weight, signature-operation cost, accumulated fees and coinbase claim satisfy four bounds. -/
DefinitionDoc Bitcoin.Within as "Within"

/-- Check those four block limits in sequence, stopping at the first failure. -/
DefinitionDoc Bitcoin.checkBudget as "checkBudget"
