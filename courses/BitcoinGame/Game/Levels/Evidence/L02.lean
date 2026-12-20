import Game.Doc.Chain

World "Evidence"
Level 2

Title "A block on the boundary"

Introduction "At height 840,000 our example uses exactly the weight and signature-operation budgets. It has 400 satoshis in fees. Compare the maximum permitted claim with one satoshi more."

open Bitcoin

Statement : checkBudget edge = true ∧ checkBudget { edge with claim := 312500401 } = false := by
  Hint "The claim must be at most the subsidy plus fees."
  decide

NewDefinition Bitcoin.checkBudget
