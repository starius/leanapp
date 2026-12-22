import Game.Metadata

open GT

World "Correlation"
Level 2
Title "Correlation is visible"

Introduction "A marginal probability ignores one person’s message. To find the probability that the row friend hears park, add the two entries in the park row. For the other friend, add the park column.

Independence would mean that the probability of both hearing park equals the product of those two marginal probabilities. The left side is one cell, `device false false`. The two parentheses on the right are the row and column sums.

Prove they disagree. So two fair recommendations from one shared coin tell each friend about the other’s message. Two independent coin flips would not."

Statement : device false false ≠ (device false false + device false true) *
    (device false false + device true false) := by
  Hint "What is the chance of two park messages under one shared coin? What would it be under independent coins?"
  Hint (hidden := true) "Each marginal is `1/2`, so the product is `1/4`. The joint event has probability `1/2`. Expand the table to verify the inequality."
  Hint (hidden := true) "Try `norm_num [device]`."
  norm_num [device]
