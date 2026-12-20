import Game.Metadata

open GT

World "Lotteries"
Level 3
Title "Why the scale matters"

Introduction "A sure `3` and the ticket from the last level have equal expected utility. Suppose we square every utility before taking the average. The sure prizes still rank in the same order, since all are nonnegative. But will the ticket still tie the sure prize?

In `(3 : ℚ)^2` the annotation specifies rational arithmetic and `^2` means square. Check the original tie, then compare the average of the squared ticket prizes with the square of the sure prize."

Statement : lottery (1/3) 9 0 = 3 ∧ lottery (1/3) (9^2) 0 > (3:ℚ)^2 := by
  Hint "Keep the original scale and the transformed scale separate."
  Hint (hidden := true) "The first goal is the old equality and the second is the new strict preference."
  Hint (hidden := true) "Try `constructor`."
  constructor
  Hint "What does one third of nine give on the old scale?"
  Hint (hidden := true) "Expand the lottery and compute the original average."
  Hint (hidden := true) "Try `norm_num [lottery]`."
  norm_num [lottery]
  Hint "Square the prizes before averaging. Squaring the old average would answer a different question."
  Hint (hidden := true) "The new ticket has average `81 / 3` and the sure prize is worth `9`."
  Hint (hidden := true) "Try `norm_num [lottery]`."
  norm_num [lottery]

Conclusion "Ranking sure outcomes is not enough to rank lotteries. A change of units that multiplies all utilities by the same positive constant and adds the same offset preserves expected-utility comparisons. Squaring can change them."
