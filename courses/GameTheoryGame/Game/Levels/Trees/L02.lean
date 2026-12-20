import Game.Metadata

open GT

World "Trees"
Level 2
Title "Commitment removes the advantage"

Introduction "Suppose the column player must commit to one fixed action before observing the coin. Refute the claim that it can always force a mismatch."

Statement : ¬ ∃ c : Bool, ∀ r : Bool, r ≠ c := by
  Hint "Assume such a choice exists and test the response `r = c`."
  intro h
  rcases h with ⟨c, wins⟩
  exact wins c rfl
