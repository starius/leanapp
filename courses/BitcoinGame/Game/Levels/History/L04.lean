import Game.Doc.Chain

World "History"
Level 4

Title "Buried deployments"

Introduction "Old, settled activations can be checked against fixed historical heights. These are sometimes called **buried deployments**. A **flag** is a Boolean that tells the interpreter to enforce a particular rule. `replayFlags height id` builds the set used in this model of Core v28.0.

| Rule | Mainnet height |
|---|---|
| Strict DER | 363,725 |
| CLTV | 388,381 |
| CSV | 419,328 |
| NULLDUMMY with SegWit | 481,824 |

Use 0 for an ordinary hash. At height 481,823, inspect `.checkSequenceVerify` for CSV and `.nullDummy` for the empty extra item in multisignature checking. Then inspect NULLDUMMY again one block later."

open Bitcoin

Statement : (replayFlags 481823 0).checkSequenceVerify = true ∧ (replayFlags 481823 0).nullDummy = false ∧ (replayFlags 481824 0).nullDummy = true := by
  Hint (strict := true) "Look up the two activation heights. The sequence rule was already active before the last row of the table."
  Hint (strict := true) (hidden := true) "Split off the CSV flag from the two NULLDUMMY comparisons."
  Hint (strict := true) (hidden := true) "Enter `constructor`."
  constructor
  Hint (strict := true) "Height 481,823 is above the CSV activation height 419,328."
  Hint (strict := true) (hidden := true) "Compute the flag for CSV at the earlier height."
  Hint (strict := true) (hidden := true) "Enter `decide`."
  decide
  Hint (strict := true) "Only the two adjacent heights for NULLDUMMY remain."
  Hint (strict := true) (hidden := true) "The first is just below 481,824 and the second is exactly there. A single `decide` handles the remaining pair."
  Hint (strict := true) (hidden := true) "Enter `decide`."
  decide

NewDefinition Bitcoin.replayFlags
