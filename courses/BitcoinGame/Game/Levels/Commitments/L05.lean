import Game.Doc.Blocks

World "Commitments"
Level 5

Title "A separate witness root"

Introduction "For the witness tree, use witness transaction IDs and give the coinbase leaf the zero digest. A matching coinbase output can commit to this root together with a reserved 32-byte value. When that commitment is present, the coinbase input witness must contain **exactly one** item holding that value.

`witnessGate active hasWitness comparison reserved` checks this part of the rule. The first two Booleans mean SegWit is active and the block contains witness data. `some true` says the supplied commitment comparison matched, `some false` says it failed and `none` means there is no commitment. The last argument is the coinbase witness list.

Show why both examples with `[]` fail, for different reasons."

open Bitcoin

Statement : witnessGate true true (some true) [] = false ∧ witnessGate true true none [] = false := by
  Hint (strict := true) "In the first example, check the shape of the reserved value. In the second, ask whether a block with witness data may omit the commitment."
  Hint (strict := true) (hidden := true) "Split the conjunction so that each failure has a separate goal."
  Hint (strict := true) (hidden := true) "Enter `constructor`."
  constructor
  Hint (strict := true) "A matching comparison cannot turn an empty list into one 32-byte item."
  Hint (strict := true) (hidden := true) "Check the result for `some true` with no reserved item."
  Hint (strict := true) (hidden := true) "Enter `decide`."
  decide
  Hint (strict := true) "There is witness data but no commitment. That combination fails under the active rule."
  Hint (strict := true) (hidden := true) "Verify the case where the comparison argument is `none`."
  Hint (strict := true) (hidden := true) "Enter `decide`."
  decide

Conclusion "Commitments let a node check that the data match. The transactions themselves must still be processed in order, and the block must stay within several limits."

NewDefinition Bitcoin.witnessGate
