import Game.Metadata

open GT

World "Correlation"
Level 3
Title "Listen to the recommendation"

Introduction "For each row recommendation, compare following it with either replacement action. Use unnormalized weights because both options share the same recommendation probability."

/-- A player gets `1` if the two choices agree, otherwise `0`. -/
DefinitionDoc GT.meetPay as "meetPay" insert "meetPay"

/-- For every recommendation and alternative, compare the payoff sums weighted by that row of the joint distribution. No division by a potentially zero recommendation probability is needed. -/
DefinitionDoc GT.obey as "obey" insert "obey"

Statement : obey device := by
  Hint "Introduce the recommendation and the alternative. Check the four comparisons with `norm_num [device, meetPay]`."
  intro r a
  cases r <;> cases a <;> norm_num [device, meetPay]

NewDefinition GT.meetPay GT.obey
