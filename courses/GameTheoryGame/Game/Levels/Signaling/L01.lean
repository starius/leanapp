import Game.Metadata

open GT

World "Signaling"
Level 1
Title "Who wants the credential?"

Introduction "A degree earns a job paying `3`, while no degree earns no job. School costs the high type `1` and the low type `4`. Check that their incentives point in opposite directions."

/-- Being hired pays `3`. A degree costs a high type `1` and a low type `4`, even if the employer declines to hire. -/
DefinitionDoc GT.signalPay as "signalPay" insert "signalPay"

Statement : signalPay true false false < signalPay true true true ∧
    signalPay false true true < signalPay false false false := by
  Hint "Subtract the education cost in the hired outcome for each type."
  constructor <;> decide

NewDefinition GT.signalPay
