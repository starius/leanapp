import Game.Metadata

open GT

World "Profiles"
Level 3
Title "A unilateral change"

Introduction "A unilateral change means one player changes its choice while everyone else keeps theirs. This is how we test whether a player can benefit on its own.

Start from `profile r c`. The function `replaceRow r c a` makes a new profile by giving the row firm action `a`. Its final argument still identifies the player. For example, changing the row action from cooperation to defection leaves a cooperating column firm cooperating. Prove both parts of this rule for any `r`, `c` and `a`."

/-- The profile `replaceRow r c a` starts at `profile r c` and changes only the row action to `a`. Query it at `false` for the row action and at `true` for the column action. -/
DefinitionDoc GT.replaceRow as "replaceRow" insert "replaceRow"

Statement (r c a : Bool) : replaceRow r c a false = a ∧ replaceRow r c a true = c := by
  Hint "What must change, and what must stay fixed?"
  Hint (hidden := true) "Separate the two player lookups at `∧`."
  Hint (hidden := true) "Try `constructor`."
  constructor
  Hint "Querying the player who made the change should give the replacement."
  Hint (hidden := true) "The final `false` selects the updated row entry, which computes to `a`."
  Hint (hidden := true) "Try `rfl`."
  rfl
  Hint "The column firm did not make the change."
  Hint (hidden := true) "The final `true` still selects `c`, whatever `a` is."
  Hint (hidden := true) "Try `rfl`."
  rfl

NewDefinition GT.replaceRow
