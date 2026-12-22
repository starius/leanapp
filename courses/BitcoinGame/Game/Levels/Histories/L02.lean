import Game.Doc.Chain

World "Histories"
Level 2

Title "A clock can catch up"

Introduction "Header timestamps have two bounds. `timeOK median nodeClock stamp` requires `median < stamp` for the parent’s median time past. It also requires `stamp ≤ nodeClock + 7200`, at most two hours ahead of the validating node’s clock. All three numbers count seconds.

Check a candidate with timestamp 8,201 and parent median 900. Compare the result when the supplied local clock reads 1,000 with the result one second later.

The header and the parent are unchanged. This example explains why the local clock must be an explicit input to this check.

The two bounds differ in kind. A timestamp at or below the median is invalid forever. A timestamp too far ahead is only rejected for now: the node may accept the same header later, once its own clock has caught up."

open Bitcoin

Statement : timeOK 900 1000 8201 = false ∧ timeOK 900 1001 8201 = true := by
  Hint "Both calls clear the median. Only the upper bound changes."
  Hint (hidden := true) "At the two instants, the upper limits are 8,200 and 8,201. Check both Boolean results together."
  Hint (hidden := true) "Enter `decide`."
  decide

NewDefinition Bitcoin.timeOK
