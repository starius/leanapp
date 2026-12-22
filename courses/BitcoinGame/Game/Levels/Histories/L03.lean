import Game.Doc.Chain

World "Histories"
Level 3

Title "Credit for a header"

Introduction "Each valid header contributes a quantity called **work**. In our model `blockWork target` uses the integer quotient `2^256 / (target + 1)`. The denominator includes one because both zero and the target itself are admitted by the comparison. The numerator counts the possible 256-bit values. If each attempt gives an independent, uniformly distributed 256-bit digest, `blockWork target` is the expected number of attempts to meet the target, rounded down.

For example, a valid target of 255 gives a denominator of 256, or `2^8`, so the credit is `2^248`. A smaller target contributes more work, up to rounding.

For the supplied valid target 65,535, determine the denominator as a power of two and verify the resulting credit."

open Bitcoin

Statement : blockWork 65535 = 2^240 := by
  Hint "Add one before dividing. The denominator 65,536 is `2^16`."
  Hint (hidden := true) "Dividing `2^256` by `2^16` leaves `2^240`. Check the concrete arithmetic with `decide`."
  Hint (hidden := true) "Enter `decide`."
  decide

NewDefinition Bitcoin.blockWork
