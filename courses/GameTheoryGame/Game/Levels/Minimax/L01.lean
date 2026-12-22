import Game.Metadata

open GT

World "Minimax"
Level 1
Title "No pure guarantee of zero"

Introduction "The row player earns `1` for matching the column face and `-1` otherwise. The type `ℤ` includes negative integers. The expression `if r = c then (1:ℤ) else -1` is the payoff from two pure choices.

Fix a row face `r`. Exhibit a column choice `c` that makes the row payoff strictly negative. The column face may depend on `r` because we are computing the worst case for each fixed row face. This does not mean the column player sees the coin during actual simultaneous play."

Statement (r : Bool) : ∃ c : Bool, (if r = c then (1:ℤ) else -1) < 0 := by
  Hint "Which relation between the two faces makes the row player lose?"
  Hint (hidden := true) "Flip the given Boolean with `!`. A witness may depend on an input already fixed."
  Hint (hidden := true) "Try `refine ⟨!r, ?_⟩`."
  refine ⟨!r, ?_⟩
  Hint "The payoff formula now compares a face with its opposite."
  Hint (hidden := true) "Split on the given face."
  Hint (hidden := true) "Try `cases r`."
  cases r
  Hint "Heads against tails is a mismatch."
  Hint (hidden := true) "The payoff is `-1`."
  Hint (hidden := true) "Try `decide`."
  decide
  Hint "Tails against heads is also a mismatch."
  Hint (hidden := true) "Check the same strict comparison in the other case."
  Hint (hidden := true) "Try `decide`."
  decide
