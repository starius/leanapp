import Game.Metadata

open GT

World "Lotteries"
Level 5
Title "Same marginals, different law"

Introduction "A mediator tosses one fair coin and tells both players to take the first action on heads and the second on tails. Each player individually hears “first” half the time. Such an individual probability is called a marginal probability.

The joint probability that both hear “first” is also `1/2` because a single toss decides both. Independent fair coins would give the product of the two marginal probabilities. Prove these figures differ. The symbol `≠` means “is not equal to.”"

Statement : (1/2 : ℚ) ≠ (1/2) * (1/2) := by
  Hint "How many equally likely pairs arise from two independent fair coins?"
  Hint (hidden := true) "Only one of the four pairs is two heads. Compare it with a single coin landing heads."
  Hint (hidden := true) "Try `norm_num`."
  norm_num

Conclusion "Two systems can give each player the very same individual chances while producing quite different pairs. We return to this distinction in the world on private recommendations."
