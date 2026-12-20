import Game.Metadata

open GT

World "Profiles"
Level 2
Title "One action per player"

Introduction "Here the input to the profile identifies the player. Show that the profile recovers both actions, even when they coincide."

/-- The profile `profile r c` assigns `r` to the row player indexed by `false` and `c` to the column player indexed by `true`. -/
DefinitionDoc GT.profile as "profile" insert "profile"

Statement (r c : Bool) : profile r c false = r ∧ profile r c true = c := by
  Hint "Split the conjunction. Each projection computes by `rfl`."
  constructor
  · rfl
  · rfl

NewDefinition GT.profile
