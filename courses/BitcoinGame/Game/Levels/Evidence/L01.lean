import Game.Doc.Chain

World "Evidence"
Level 1

Title "Two reference cases"

Introduction "Bitcoin Core v28.0 ships a file of Script test cases. Each case lists the scripts, the active flags and the expected result. We adapt cases 33 and 627 of its test data, counting from zero. Both use the locking program `[118, 99, 104]`, written `DUP IF ENDIF`.

`DUP` copies the top item. `IF` consumes that copy as a condition. There are no instructions in the branch, so the original item remains on top. The unlocking byte 81 pushes 1 and the unlocking byte 0 pushes an empty item.

The expected verdicts are success and a false final value. Compare `legacyPair` on the two examples. They need no signatures. Our comparison covers only these Boolean outcomes."

open Bitcoin

Statement : legacyPair [81] [118,99,104] = true ∧ legacyPair [0] [118,99,104] = false := by
  Hint (strict := true) "The copy is consumed. Which of the two original stack items is true?"
  Hint (strict := true) (hidden := true) "Separate the true and false fixtures into their own proof goals."
  Hint (strict := true) (hidden := true) "Enter `constructor`."
  constructor
  Hint (strict := true) "After pushing 1 the conditional consumes a copy, leaving the original 1 as the result."
  Hint (strict := true) (hidden := true) "Evaluate the two scripts together with the kernel tactic."
  Hint (strict := true) (hidden := true) "Enter `decide +kernel`."
  decide +kernel
  Hint (strict := true) "The empty item survives the second conditional. The final truth test fails even though the program finishes."
  Hint (strict := true) (hidden := true) "Check the second recorded Boolean result with the kernel."
  Hint (strict := true) (hidden := true) "Enter `decide +kernel`."
  decide +kernel
