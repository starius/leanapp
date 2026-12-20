import Game.Metadata

open GT

World "Trees"
Level 1
Title "See the coin first"

Introduction "Change the timing of matching pennies. The column player now sees the row coin. Construct a plan that always produces a mismatch."

Statement : ∃ plan : Bool → Bool, ∀ r, r ≠ plan r := by
  Hint "A plan can depend on the observation. Try `refine ⟨fun r => !r, ?_⟩`."
  refine ⟨fun r => !r, ?_⟩
  intro r
  cases r <;> decide
