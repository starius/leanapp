import Game.Metadata

open GT

World "Minimax"
Level 1
Title "No pure guarantee of zero"

Introduction "Every pure row choice has a reply that makes it lose. Exhibit one against each of the two rows."

Statement (r : Bool) : ∃ c : Bool, (if r = c then (1:ℤ) else -1) < 0 := by
  Hint "Choose the opposite action with `refine ⟨!r, ?_⟩` and split on `r`."
  refine ⟨!r, ?_⟩
  cases r <;> decide
