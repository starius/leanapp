import Game.Doc.Script

World "Spending"
Level 1

Title "Finish our payment"

Introduction "Return to our 5,000-sat coin. `sourceInput.scriptSig` is the unlocking script `[82, 83]`. The old coin’s `original.lockedBy` is `[147, 85, 135]`, meaning add, push 5, compare.

`legacyPair unlock lock` runs the first program on an empty stack and passes its final stack to the second. It requires both executions to succeed and the final top item to be true.

| After | Stack, top first |
|---|---|
| Push 2, push 3 | `[[3], [2]]` |
| Add | `[[5]]` |
| Push 5 | `[[5], [5]]` |

Prove that the final comparison accepts. Anyone who knows the two numbers could satisfy this example. It offers no protection for real money."

open Bitcoin

Statement : legacyPair sourceInput.scriptSig original.lockedBy = true := by
  Hint "The two scripts have separate instruction streams, but the second receives the first script’s stack."
  Hint (hidden := true) "The last two byte strings are identical. `OP_EQUAL` leaves `[1]` on top. Use the kernel check for the complete pair."
  Hint (hidden := true) "Enter `decide +kernel`."
  decide +kernel

NewDefinition Bitcoin.legacyPair Bitcoin.sourceInput
