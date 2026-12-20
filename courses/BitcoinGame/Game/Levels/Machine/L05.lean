import Game.Doc.Script

World "Machine"
Level 5

Title "False without an error"

Introduction "The opcode 135, `OP_EQUAL`, compares the top two byte strings. It removes both and pushes `[1]` if they are equal or the empty item `[]` if they differ.

`topTrue result` checks that execution returned successfully with a truthy top item. An error, an empty stack or a false top item all fail this test.

Use the unequal items `[2]` and `[3]`. Prove first that the program returns normally with one empty item, then that this result fails the truth test."

open Bitcoin

Statement : execute [135] [[2],[3]] = .ok [[]] ∧ topTrue (.ok [[]]) = false := by
  Hint (strict := true) "Separate the outcome of the instruction from the decision about that outcome."
  Hint (strict := true) (hidden := true) "Use the conjunction tactic. The left goal describes a completed execution, the right goal inspects its top item."
  Hint (strict := true) (hidden := true) "Enter `constructor`."
  constructor
  Hint (strict := true) "The inputs differ, so the interpreter pushes the empty byte string. The stack still contains one item."
  Hint (strict := true) (hidden := true) "Run the kernel check on the interpreter trace."
  Hint (strict := true) (hidden := true) "Enter `decide +kernel`."
  decide +kernel
  Hint (strict := true) "The second goal already supplies the result `.ok [[]]`. Its only item represents false."
  Hint (strict := true) (hidden := true) "You can compute this small truth test by reflexivity."
  Hint (strict := true) (hidden := true) "Enter `rfl`."
  rfl

NewDefinition Bitcoin.topTrue
