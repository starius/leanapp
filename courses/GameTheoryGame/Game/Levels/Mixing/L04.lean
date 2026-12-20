import Game.Metadata

open GT

World "Mixing"
Level 4
Title "The fair pair is Nash"

Introduction "Test the fair pair against every unilateral change, including changes to a biased coin. In `pennies p q` the first probability belongs to the row player and the second to the column player.

The row player wants this number high, so changing only `p` must not raise it. The column player gets its negative and wants the row payoff low, so changing only `q` must not lower it. Show both inequalities. They actually hold as equalities for all rational inputs, so no bounds are needed here."

Statement (p q : ℚ) : pennies p (1/2) ≤ pennies (1/2) (1/2) ∧
    pennies (1/2) (1/2) ≤ pennies (1/2) q := by
  Hint "Whenever one coin is fair, the other player’s gains and losses balance."
  Hint (hidden := true) "Expand both layers of weighted averages using their definition names."
  Hint (hidden := true) "Try `unfold pennies lottery`."
  unfold pennies lottery
  Hint "The first comparison changes the row coin. The second changes the column coin."
  Hint (hidden := true) "Separate the two unilateral deviations."
  Hint (hidden := true) "Try `constructor`."
  constructor
  Hint "With the column fair, the terms involving `p` cancel."
  Hint (hidden := true) "Combine the arithmetic terms on the two sides. Both sides are zero."
  Hint (hidden := true) "Try `linarith`."
  linarith
  Hint "With the row fair, the column also cannot improve."
  Hint (hidden := true) "The terms involving `q` now cancel in the same way."
  Hint (hidden := true) "Try `linarith`."
  linarith

Conclusion "Each player is best responding to the other’s fair coin. This mixed Nash equilibrium exists even though every pure pair let someone improve."
