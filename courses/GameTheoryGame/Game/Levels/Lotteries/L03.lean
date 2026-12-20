import Game.Metadata

open GT

World "Lotteries"
Level 3
Title "Why the scale matters"

Introduction "The ticket ties a sure `3` on the original scale. Squaring both nonnegative prizes preserves their ranking. Show that averaging the transformed utilities now favors the ticket."

Statement : lottery (1/3) 9 0 = 3 ∧ lottery (1/3) (9^2) 0 > (3:ℚ)^2 := by
  Hint "Evaluate each side with `norm_num [lottery]`."
  constructor <;> norm_num [lottery]

Conclusion "An increasing transformation can change lottery rankings. Positive affine transformations preserve expected-utility comparisons."
