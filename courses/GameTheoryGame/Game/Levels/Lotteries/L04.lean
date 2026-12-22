import Game.Metadata

open GT

World "Lotteries"
Level 4
Title "Independent draws"

Introduction "Two players randomize independently. Knowing one draw tells you nothing about the other, so the probability of a particular pair is the product of the individual probabilities.

The first player takes their first action with probability `p`, and the second player takes their first action with probability `q`. For example, the chance that only the first player takes the first action is `p * (1 - q)`. Show that the four possible pairs account for all the probability. The formula is an algebraic identity even without the probability bounds."

Statement (p q : ℚ) : p*q + p*(1-q) + (1-p)*q + (1-p)*(1-q) = 1 := by
  Hint "Group the two outcomes where the first player takes the first action. What is their total?"
  Hint (hidden := true) "Those terms add to `p` and the other two add to `1 - p`. The tactic `ring` expands products and collects matching terms to check a polynomial identity."
  Hint (hidden := true) "Try `ring`."
  ring

NewTactic ring
