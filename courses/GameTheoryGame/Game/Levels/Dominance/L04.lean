import Game.Metadata

open GT

World "Dominance"
Level 4
Title "Delete a row first"

Introduction "In a new game the rows are `(3,2), (2,0)` and `(1,0), (0,2)`. Prove the first row dominates, although the column player prefers different columns on different rows."

/-- In row order the payoffs are `(3,2), (2,0)` and `(1,0), (0,2)`. The column player wants to match the row. -/
DefinitionDoc GT.eliminate as "eliminate" insert "eliminate"

Statement : (∀ c, (eliminate true c).1 < (eliminate false c).1) ∧
    (eliminate true false).2 < (eliminate true true).2 ∧
    (eliminate false true).2 < (eliminate false false).2 := by
  Hint "Check the two row comparisons, then compare column payoffs within each row."
  constructor
  · intro c
    cases c <;> decide
  · constructor <;> decide

NewDefinition GT.eliminate
