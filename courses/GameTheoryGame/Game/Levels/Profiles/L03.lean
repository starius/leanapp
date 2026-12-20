import Game.Metadata

open GT

World "Profiles"
Level 3
Title "A unilateral change"

Introduction "The row firm can change its own action. Prove that changing it to `a` still leaves the column action at `c`."

/-- The row player can replace its own action with `a`. The original profile is `profile r c`. -/
DefinitionDoc GT.replaceRow as "replaceRow" insert "replaceRow"

Statement (r c a : Bool) : replaceRow r c a false = a ∧ replaceRow r c a true = c := by
  Hint "Use `constructor`. Both player indices are known, so each update reduces directly."
  constructor
  · rfl
  · rfl

NewDefinition GT.replaceRow
