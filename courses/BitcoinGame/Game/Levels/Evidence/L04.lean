import Game.Doc.Chain

World "Evidence"
Level 4

Title "All budgets, both directions"

Introduction "Prove that the executable checks accept exactly the budgets satisfying the four mathematical bounds. This time the input is arbitrary."

open Bitcoin

Statement (b : Budget) : checkBudget b = true ↔ Within b := by
  Hint "Simplify both definitions together. The early exits encode the same inequalities as the conjunction."
  simp [checkBudget, Within]

Conclusion "You connected an executable check to its specification. The result assumes correctly measured block data. It does not certify a node, every historical rule or any real payment."
