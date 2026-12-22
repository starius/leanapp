import Game.Metadata

open GT

World "Information"
Level 3
Title "The value of a signal"

Introduction "A correct guess earns `1` and a wrong guess earns `0`. The states are equally likely. If the state is revealed first, the player can always copy it and earn one. How much is that information worth compared with a fixed guess?

The lottery’s first prize is the reward in state `true`, where guessing `true` wins. Its second prize is the reward in state `false`, where guessing `false` wins. Each `if guess then … else …` gives the reward in one state. Prove that either fixed guess earns strictly less on average than seeing the state first."

Statement (guess : Bool) : lottery (1/2) (if guess then 1 else 0) (if guess then 0 else 1) < 1 := by
  Hint "Whichever fixed guess you choose, how many states does it get right?"
  Hint (hidden := true) "Check the two possible guesses separately."
  Hint (hidden := true) "Try `cases guess`."
  cases guess
  Hint "Guessing false loses in the first state and wins in the second."
  Hint (hidden := true) "Compute the average of zero and one with equal weights."
  Hint (hidden := true) "Try `norm_num [lottery]`."
  norm_num [lottery]
  Hint "Guessing true reverses the two rewards."
  Hint (hidden := true) "The same average is still below one."
  Hint (hidden := true) "Try `norm_num [lottery]`."
  norm_num [lottery]

Conclusion "Here the signal raises expected payoff from one half to one. Its value in this decision is the difference, one half."
