import Game.Metadata

open GT

World "Correlation"
Level 3
Title "Listen to the recommendation"

Introduction "Suppose the column friend obeys. The row friend hears recommendation `r` and considers action `a` instead. The meeting payoff `meetPay a c` is one when the chosen place `a` matches the other friend’s place `c` and zero otherwise.

The test `obey law` compares acting on `a` with obeying `r`, for each possible `r` and `a`. On the left, weight the alternative payoff by `law r false` and `law r true` and add. On the right use the same weights but choose `r`. Changing your action does not change which message you heard.

For example, after hearing park, the weights are `1/2` for the other friend at the park and `0` for the café. Dividing both sides by the chance of hearing park would give conditional expectations. Keeping the common factor also works for messages of probability zero. Show that disobeying never improves the weighted payoff."

/-- The payoff `meetPay a c` is one when your action `a` and the other friend’s choice `c` coincide. Otherwise it is zero. -/
DefinitionDoc GT.meetPay as "meetPay" insert "meetPay"

/-- For every recommendation `r` and alternative `a`, weight the two meeting payoffs for `a` by `law r false` and `law r true`. The sum must be no larger than the sum obtained by choosing `r` with the same weights. -/
DefinitionDoc GT.obey as "obey" insert "obey"

Statement : obey device := by
  Hint "What information does the row friend have when choosing how to respond?"
  Hint (hidden := true) "Fix the recommendation received, which determines the row of weights."
  Hint (hidden := true) "Try `intro r`."
  intro r
  Hint "Compare obeying with an arbitrary replacement action."
  Hint (hidden := true) "Name the action that might be taken in place of the recommendation."
  Hint (hidden := true) "Try `intro a`."
  intro a
  Hint "Hearing park and hearing café give different information about the other friend."
  Hint (hidden := true) "Separate the two rows of the table."
  Hint (hidden := true) "Try `cases {r}`."
  cases r
  Hint "After the park message the only possible meeting place is the park."
  Hint (hidden := true) "Compare each alternative with going to the park using the first row of `device` and the meeting payoff."
  Hint (hidden := true) "Try `cases {a} <;> norm_num [device, meetPay]`."
  cases a <;> norm_num [device, meetPay]
  Hint "After the café message only the café has positive weight."
  Hint (hidden := true) "Check both alternatives again with the second row of `device`."
  Hint (hidden := true) "Try `cases {a} <;> norm_num [device, meetPay]`."
  cases a <;> norm_num [device, meetPay]

NewDefinition GT.meetPay GT.obey
