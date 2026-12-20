import Game.Metadata

open GT

World "Dominance"
Level 4
Title "Delete a row first"

Introduction "In a new game, `false` means first and `true` means second for either player. Read `eliminate r c` as another payoff table, before any choices are removed.

| Row / Column | First | Second |
|---|---|---|
| First | `(3, 2)` | `(2, 0)` |
| Second | `(1, 0)` | `(0, 2)` |

Can we cross out the second row? The first claim compares row payoffs down each column. The other two compare column payoffs across each row. Show that the row player has a strict preference independent of the column, while the column player’s preference depends on the row."

/-- In row order the payoffs are `(3,2), (2,0)` and `(1,0), (0,2)`. The column player wants to match the row. -/
DefinitionDoc GT.eliminate as "eliminate" insert "eliminate"

Statement : (∀ c, (eliminate true c).1 < (eliminate false c).1) ∧
    (eliminate true false).2 < (eliminate true true).2 ∧
    (eliminate false true).2 < (eliminate false false).2 := by
  Hint "Separate the row player’s dominance test from the two column comparisons."
  Hint (hidden := true) "The universal claim comes first."
  Hint (hidden := true) "Try `constructor`."
  constructor
  Hint "Compare rows while holding the opponent’s action fixed."
  Hint (hidden := true) "Name the column choice."
  Hint (hidden := true) "Try `intro c`."
  intro c
  Hint "Read vertically in each of the two columns."
  Hint (hidden := true) "Split on `{c}`."
  Hint (hidden := true) "Try `cases {c}`."
  cases c
  Hint "With the first column fixed, compare the row payoffs from bottom to top."
  Hint (hidden := true) "Check `1 < 3`."
  Hint (hidden := true) "Try `decide`."
  decide
  Hint "Repeat that comparison in the second column."
  Hint (hidden := true) "Check `0 < 2`."
  Hint (hidden := true) "Try `decide`."
  decide
  Hint "Now switch to the second entries. Does the preferred column change with the row?"
  Hint (hidden := true) "Separate the bottom-row comparison from the top-row comparison."
  Hint (hidden := true) "Try `constructor`."
  constructor
  Hint "On the bottom row, the column player wants the second column."
  Hint (hidden := true) "The column payoff rises from `0` to `2`."
  Hint (hidden := true) "Try `decide`."
  decide
  Hint "On the top row, the column player wants the first column."
  Hint (hidden := true) "The comparison now reads from right to left."
  Hint (hidden := true) "Try `decide`."
  decide

NewDefinition GT.eliminate
