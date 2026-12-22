import Game.Metadata

open GT

World "Profiles"
Level 2
Title "One action per player"

Introduction "The outcome depends on who chose what. A profile stores this assignment. Write `profile r c` for the profile in which the row firm plays `r` and the column firm plays `c`. A third argument asks whose action to read. Here `false` names the row firm and `true` names the column firm.

For example, `profile true false false` returns `true`. The final `false` asks about the row firm, and the first `true` was its action. The variables `r c : Bool` stand for any choices. Prove that both lookups always recover the right actions, even when the actions coincide."

/-- The profile `profile r c` assigns `r` to the row player indexed by `false` and `c` to the column player indexed by `true`. -/
DefinitionDoc GT.profile as "profile" insert "profile"

Statement (r c : Bool) : profile r c false = r ∧ profile r c true = c := by
  Hint "The first equality checks the row lookup and the second checks the column lookup."
  Hint (hidden := true) "Use the same tactic that separated the table check from the payoff comparison."
  Hint (hidden := true) "Try `constructor`."
  constructor
  Hint "The last input is `false`, so this lookup returns the row action `r`."
  Hint (hidden := true) "Lean can evaluate the player index even though it does not know the value of `r`."
  Hint (hidden := true) "Try `rfl`."
  rfl
  Hint "The last input now requests the column player. The answer is the second stored action."
  Hint (hidden := true) "Both sides reduce to `c`."
  Hint (hidden := true) "Try `rfl`."
  rfl

NewDefinition GT.profile
