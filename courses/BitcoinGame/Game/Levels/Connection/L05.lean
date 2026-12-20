import Game.Doc.Blocks

World "Connection"
Level 5

Title "Two resource limits"

Introduction "Mainnet limits block **weight** and the cost of signature operations separately. A block must pass both limits.

`weight base total` is `3 * base + total`. The base size omits witness data. The total includes it, so a base byte counts four times in all. Both sizes include the header. The maximum is 4,000,000 weight units.

`sigCost legacy p2sh witness` computes `4 * (legacy + p2sh) + witness` for the supplied operation counts and witness cost. Its limit is 80,000 units.

Check a block with 900,000 base bytes and 1,300,000 total bytes. Show how one extra unit of witness cost puts the **other** resource over its limit."

open Bitcoin

Statement : weight 900000 1300000 = 4000000 ∧ 80000 < sigCost 19000 1000 1 := by
  Hint (strict := true) "Compute the two budgets independently. Being exactly at one limit cannot offset exceeding the other."
  Hint (strict := true) (hidden := true) "Split the weight equality from the strict cost inequality."
  Hint (strict := true) (hidden := true) "Enter `constructor`."
  constructor
  Hint (strict := true) "Three copies of 900,000 plus 1,300,000 reach the weight limit exactly."
  Hint (strict := true) (hidden := true) "Evaluate the weight equality."
  Hint (strict := true) (hidden := true) "Enter `decide`."
  decide
  Hint (strict := true) "The legacy and P2SH counts sum to 20,000. Multiplying by four already uses the whole allowance."
  Hint (strict := true) (hidden := true) "Add the witness unit once. Check that the resulting cost is strictly above 80,000."
  Hint (strict := true) (hidden := true) "Enter `decide`."
  decide

Conclusion "A block’s data and transactions are only part of the decision. A node must also check the header in the context of its parent."

NewDefinition Bitcoin.weight Bitcoin.sigCost
