import Game.Metadata

open GT

World "Mixing"
Level 2
Title "Make the opponent indifferent"

Introduction "A fair column coin erases the row player’s advantage. Check both pure row actions against it."

Statement : pennies 1 (1/2) = 0 ∧ pennies 0 (1/2) = 0 := by
  Hint "Unfold the nested averages using `norm_num [pennies, lottery]`."
  constructor <;> norm_num [pennies, lottery]
