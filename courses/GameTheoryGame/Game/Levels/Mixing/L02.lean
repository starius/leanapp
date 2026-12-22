import Game.Metadata

open GT

World "Mixing"
Level 2
Title "Make the opponent indifferent"

Introduction "Now `pennies p q` denotes the row player’s expected payoff. The players independently show heads with probabilities `p` and `q`. With a fair column coin, `q = 1/2`. Row heads for certain means `p = 1`, and tails for certain means `p = 0`.

For a fixed row face, average the match payoff `1` and the mismatch payoff `-1` over the column draw. Prove both pure row choices have expected payoff zero. Equal payoffs make the row player indifferent between them."

/-- The expected row payoff `pennies p q` uses probability `p` of row heads and `q` of column heads. The row player earns `1` on a match and `-1` otherwise. Average over the column coin first, then over the row coin. -/
DefinitionDoc GT.pennies as "pennies" insert "pennies"

Statement : pennies 1 (1/2) = 0 ∧ pennies 0 (1/2) = 0 := by
  Hint "First imagine showing heads every time, then tails every time."
  Hint (hidden := true) "Separate the two pure choices."
  Hint (hidden := true) "Try `constructor`."
  constructor
  Hint "Row heads wins against heads and loses against tails, with equal chances."
  Hint (hidden := true) "Expand `pennies` and its inner and outer `lottery` averages before doing the arithmetic."
  Hint (hidden := true) "Try `norm_num [pennies, lottery]`."
  norm_num [pennies, lottery]
  Hint "Row tails reverses the two payoffs but leaves the chances unchanged."
  Hint (hidden := true) "Evaluate the same averages with row probability zero."
  Hint (hidden := true) "Try `norm_num [pennies, lottery]`."
  norm_num [pennies, lottery]

NewDefinition GT.pennies
