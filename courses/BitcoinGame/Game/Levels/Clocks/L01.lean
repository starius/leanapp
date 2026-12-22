import Game.Doc.Blocks

World "Clocks"
Level 1

Title "Strictly past the height"

Introduction "Each input carries a 32-bit sequence number. The maximum value `0xffffffff` is called **final**. If every input is final, the transaction’s absolute lock is ignored. Any other value leaves the lock in force.

`finalAt height clock lock sequences` tests whether this transaction-level lock permits inclusion. Zero means no lock. Positive values below 500,000,000 represent heights. Larger values, including 500,000,000 itself, represent timestamps. Timestamps count seconds since 1 January 1970 UTC, called **Unix time**. The threshold 500,000,000 falls in November 1985, long before Bitcoin, so every real timestamp lies above it. Block heights will stay below it for thousands of years.

When the lock is in force, its value must be **strictly less** than the reference. For a height lock that is the height of the block that includes the transaction. The next level gives the reference for a timestamp lock. For lock 7 the first eligible height is 8. Here `[1]` is a list of one nonfinal sequence number. Test lock 200 at heights 200 and 201. The clock argument is unused in this case."

open Bitcoin

Statement : finalAt 200 0 200 [1] = false ∧ finalAt 201 0 200 [1] = true := by
  Hint (strict := true) "The lock is a height and the input is nonfinal. Is 200 strictly below 200?"
  Hint (strict := true) (hidden := true) "Split the conjunction to check the boundary and the next height separately."
  Hint (strict := true) (hidden := true) "Enter `constructor`."
  constructor
  Hint (strict := true) "Equality does not clear this absolute lock."
  Hint (strict := true) (hidden := true) "Check the concrete rejection at height 200."
  Hint (strict := true) (hidden := true) "Enter `decide`."
  decide
  Hint (strict := true) "At height 201 the threshold is in the past."
  Hint (strict := true) (hidden := true) "Verify the positive comparison at the next height."
  Hint (strict := true) (hidden := true) "Enter `decide`."
  decide

NewDefinition Bitcoin.finalAt
