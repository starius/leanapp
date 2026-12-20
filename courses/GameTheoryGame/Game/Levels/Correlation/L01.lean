import Game.Metadata

open GT

World "Correlation"
Level 1
Title "A joint law"

Introduction "The function `device r c` gives the probability that the row friend is told `r` and the column friend is told `c`. The numbers in this table are probabilities of pairs of messages.

| Row / Column | Park (`false`) | Café (`true`) |
|---|---|---|
| Park (`false`) | `1/2` | `0` |
| Café (`true`) | `0` | `1/2` |

For example, the mediator never says park to one and café to the other. Before using this table to reason about incentives, prove it is a probability distribution. Every entry must be nonnegative and the sum of all four must be one."

/-- The joint probability `device r c` is one half when the recommendations match and zero when they differ. Each friend receives a fair individual recommendation. -/
DefinitionDoc GT.device as "device" insert "device"

Statement : (∀ r c, 0 ≤ device r c) ∧
    device false false + device false true + device true false + device true true = 1 := by
  Hint "What two facts make a table of weights a probability distribution?"
  Hint (hidden := true) "Split the entry-by-entry check from the check of the total."
  Hint (hidden := true) "Try `constructor`."
  constructor
  Hint "Consider an arbitrary pair of recommendations."
  Hint (hidden := true) "First name the row friend’s recommendation."
  Hint (hidden := true) "Try `intro r`."
  intro r
  Hint "The second recommendation indexes a column in the table."
  Hint (hidden := true) "Introduce the column choice before evaluating the entry."
  Hint (hidden := true) "Try `intro c`."
  intro c
  Hint "Each entry is either one half or zero."
  Hint (hidden := true) "Check the four pairs by cases. The tactic `norm_num [device]` evaluates the rational entries."
  Hint (hidden := true) "Try `cases {r} <;> cases {c} <;> norm_num [device]`."
  cases r <;> cases c <;> norm_num [device]
  Hint "How much mass lies on the two matching pairs together?"
  Hint (hidden := true) "Compute the sum `1/2 + 0 + 0 + 1/2` using the same table."
  Hint (hidden := true) "Try `norm_num [device]`."
  norm_num [device]

NewDefinition GT.device
