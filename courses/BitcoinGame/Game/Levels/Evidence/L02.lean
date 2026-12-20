import Game.Doc.Chain

World "Evidence"
Level 2

Title "A block on the boundary"

Introduction "The record `edge` contains six measurements for a block at height 840,000. The function `checkBudget` returns `true` only if four checks all pass. It stops at the first failure.

| Check | Example | Maximum |
|---|---|---|
| Weight from base 900,000 and total 1,300,000 | 4,000,000 | 4,000,000 |
| Signature-operation cost | 80,000 | 80,000 |
| Total fees | 400 | `maxMoney` |
| Coinbase claim | 312,500,400 | Subsidy + 400 |

The subsidy at this height is 312,500,000 sats. In Lean, `{ edge with claim := 312500401 }` copies the record and changes only the claim. Prove that the original passes but one satoshi more fails."

open Bitcoin

Statement : checkBudget edge = true ∧ checkBudget { edge with claim := 312500401 } = false := by
  Hint (strict := true) "The weight and operation cost are exactly at their limits. Both checks allow equality. Look at the reward cap next."
  Hint (strict := true) (hidden := true) "Split the original record from the record with the changed claim."
  Hint (strict := true) (hidden := true) "Enter `constructor`."
  constructor
  Hint (strict := true) "All four quantities are within bounds. The claim uses the entire subsidy and all fees."
  Hint (strict := true) (hidden := true) "Evaluate `checkBudget` on the fixed record."
  Hint (strict := true) (hidden := true) "Enter `decide`."
  decide
  Hint (strict := true) "Changing the claim leaves the fees and subsidy unchanged. The last check now exceeds its limit by one."
  Hint (strict := true) (hidden := true) "Check the verdict on the updated record."
  Hint (strict := true) (hidden := true) "Enter `decide`."
  decide

NewDefinition Bitcoin.checkBudget Bitcoin.edge Bitcoin.Budget
