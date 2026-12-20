import Game.Metadata

open GT

World "Mixing"
Level 1
Title "No safe pure pair"

Introduction "For any two revealed actions, show that someone can improve. When the coins differ the row player wants to match. Otherwise the column player wants to differ."

/-- Use `left` to establish the first alternative. -/
TacticDoc left

/-- Use `right` to establish the second alternative. -/
TacticDoc right

/-- Row utility in matching pennies. The inner lotteries average over the column coin, then the outer lottery averages over the row coin. -/
DefinitionDoc GT.pennies as "pennies" insert "pennies"

Statement (r c : Bool) : (∃ a, a = c ∧ r ≠ c) ∨ (∃ b, r ≠ b ∧ r = c) := by
  Hint "Split with `by_cases h : r = c`. If the coins match, change the column coin to `!r`. Otherwise choose `c` for the row."
  by_cases h : r = c
  · right
    exact ⟨!r, by cases r <;> decide, h⟩
  · left
    exact ⟨c, rfl, h⟩

NewTactic by_cases exact left right
NewDefinition GT.pennies
