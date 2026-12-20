import Game.Doc.Chain

World "History"
Level 5

Title "Activation and replay"

Introduction "Taproot activated on mainnet at height 709,632. `deploymentHeight h` records whether `h` is at or beyond that historical threshold. In contrast, `replayFlags h id` normally enables the Taproot script flag even when replaying earlier known blocks.

The constant `tapException` names a particular earlier block at height 692,261 for which the flag must be off. A zero hash here represents an ordinary case.

At this single height, establish three facts. Activation is still in the future. The ordinary replay flag is on. The flag for the specific exception is off. This is why the historical activation question and the replay question need different inputs."

open Bitcoin

Statement : deploymentHeight 692261 = false ∧ (replayFlags 692261 0).taproot = true ∧ (replayFlags 692261 tapException).taproot = false := by
  Hint (strict := true) "First place the given height on the activation timeline. Then look at the two block identities."
  Hint (strict := true) (hidden := true) "Split off the historical threshold check. It depends only on height."
  Hint (strict := true) (hidden := true) "Enter `constructor`."
  constructor
  Hint (strict := true) "Height 692,261 is below 709,632."
  Hint (strict := true) (hidden := true) "Evaluate the historical activation test."
  Hint (strict := true) (hidden := true) "Enter `decide`."
  decide
  Hint (strict := true) "At the same height the ordinary hash and the named exception lead to different flags."
  Hint (strict := true) (hidden := true) "Keep the height fixed. Check the two remaining flag projections together."
  Hint (strict := true) (hidden := true) "Enter `decide`."
  decide

Conclusion "You have checked a specific replay schedule for one network and client version. A record of activated heights alone would miss the identity and ancestry conditions in these examples."

NewDefinition Bitcoin.deploymentHeight Bitcoin.tapException
