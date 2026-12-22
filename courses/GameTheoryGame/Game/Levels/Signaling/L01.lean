import Game.Metadata

open GT

World "Signaling"
Level 1
Title "Who wants the credential?"

Introduction "Assume the employer hires exactly the workers with degrees. In `signalPay high degree hired` the three Booleans mean, in order, high productivity, having a degree and getting the job. The result is the wage minus the worker’s cost of studying. The job pays three. Studying is easier for a high-productivity worker, so the cost is 1 for the high type and 4 for the low type. The cost is paid even if the employer refuses to hire.

| Type | No degree, no job | Degree, job |
|---|---|---|
| High (`true`) | `0` | `3 - 1` |
| Low (`false`) | `0` | `3 - 4` |

Show that only the high type wants the credential. The second inequality puts the credential on the left because we expect the low type to prefer going without it."

/-- In `signalPay high degree hired` the worker gets three if hired and zero otherwise. Earning a degree costs a high type one and a low type four in effort, regardless of whether the worker is hired. -/
DefinitionDoc GT.signalPay as "signalPay" insert "signalPay"

Statement : signalPay true false false < signalPay true true true ∧
    signalPay false true true < signalPay false false false := by
  Hint "Does the same wage cover both workers’ costs?"
  Hint (hidden := true) "Separate the high worker’s comparison from the low worker’s comparison."
  Hint (hidden := true) "Try `constructor`."
  constructor
  Hint "Studying costs the high worker one unit of effort, and the job then pays three."
  Hint (hidden := true) "Check that the resulting net payoff exceeds zero."
  Hint (hidden := true) "Try `decide`."
  decide
  Hint "The low worker would need four units of effort to earn the same degree."
  Hint (hidden := true) "Check that the resulting net payoff is below zero."
  Hint (hidden := true) "Try `decide`."
  decide

NewDefinition GT.signalPay
