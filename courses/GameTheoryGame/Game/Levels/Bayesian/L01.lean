import Game.Metadata

open GT

World "Bayesian"
Level 1
Title "Condition on your own type"

Introduction "At the premium price an unsuccessful purchase costs either type `2`. A success pays a high type `5` and a low type `1`. Show the two types disagree about buying. Declining always pays zero."

/-- At the premium price, no purchase pays zero. On success, buying pays `5` to a high type and `1` to a low type. Failure pays `-2` to either. -/
DefinitionDoc GT.typePay as "typePay" insert "typePay"

/-- Twice the expected payoff at the premium price, conditional on the buyer’s own type. Sum the two equally likely performance outcomes. -/
DefinitionDoc GT.interim as "interim" insert "interim"

Statement : interim true false < interim true true ∧ interim false true < interim false false := by
  Hint "Compare the sums over the two performance outcomes separately for each type."
  constructor <;> decide

NewDefinition GT.typePay GT.interim
