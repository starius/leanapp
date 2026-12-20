import Game.Metadata

open GT

World "Lotteries"
Level 4
Title "Independent draws"

Introduction "Two players independently choose their first actions with probabilities `p` and `q`. Sum the four joint probabilities."

Statement (p q : ℚ) : p*q + p*(1-q) + (1-p)*q + (1-p)*(1-q) = 1 := by
  Hint "Expand and collect terms with `ring`. The identity holds algebraically even before checking the probability bounds."
  ring

NewTactic ring
