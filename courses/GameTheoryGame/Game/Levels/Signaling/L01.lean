import Game.Metadata

open GT

World "Signaling"
Level 1
Title "Who wants the credential?"

Introduction "Assume the employer hires exactly the workers with degrees. In `signalPay high degree hired` the three Booleans mean, in order, high productivity, having a degree and getting the job. The result is the worker’s wage minus tuition. The job pays three. Tuition is paid even if the employer refuses to hire.

| Type | No degree, no job | Degree, job |
|---|---|---|
| High (`true`) | `0` | `3 - 1` |
| Low (`false`) | `0` | `3 - 4` |

Show that only the high type wants the credential. The second inequality puts the credential on the left because we expect the low type to prefer going without it."

/-- In `signalPay high degree hired` the worker gets three if hired and zero otherwise. A degree costs a high type one and a low type four regardless of whether the worker is hired. -/
DefinitionDoc GT.signalPay as "signalPay" insert "signalPay"

Statement : signalPay true false false < signalPay true true true ∧
    signalPay false true true < signalPay false false false := by
  Hint "Does the same wage cover both workers’ costs?"
  Hint (hidden := true) "Separate the high worker’s comparison from the low worker’s comparison."
  Hint (hidden := true) "Try `constructor`."
  constructor
  Hint "The high worker pays one for the degree and then earns three."
  Hint (hidden := true) "Check that the resulting net payoff exceeds zero."
  Hint (hidden := true) "Try `decide`."
  decide
  Hint "The low worker would have to pay four for the same job."
  Hint (hidden := true) "Check that the resulting net payoff is below zero."
  Hint (hidden := true) "Try `decide`."
  decide

NewDefinition GT.signalPay
