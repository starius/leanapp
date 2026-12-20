import Game.Metadata

open GT

World "Information"
Level 3
Title "The value of a signal"

Introduction "A correct guess pays `1`. The two hidden states are equally likely. For each fixed guess, compare its expected payoff with the payoff `1` from seeing the state first."

Statement (guess : Bool) : lottery (1/2) (if guess then 1 else 0) (if guess then 0 else 1) < 1 := by
  Hint "Split on the fixed guess and average over the two states."
  cases guess <;> norm_num [lottery]
