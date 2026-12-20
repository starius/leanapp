import Game.Doc.Script

World "Spending"
Level 1

Title "Finish our payment"

Introduction "The input pushes 2 and 3. The previous output runs `ADD 5 EQUAL`. Check the true top item after two separate script executions."

open Bitcoin

Statement : legacyPair sourceInput.scriptSig original.lockedBy = true := by
  Hint "Use `decide +kernel` to evaluate both scripts."
  decide +kernel

NewDefinition Bitcoin.legacyPair
