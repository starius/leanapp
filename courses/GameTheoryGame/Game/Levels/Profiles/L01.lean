import Game.Metadata

open GT

World "Profiles"
Level 1
Title "Who gets the five?"

Introduction "Two firms can cooperate by keeping a shared agreement or defect by breaking it. Lean’s type `Bool` has two values. In this game `false` means cooperate and `true` means defect. Neither value says whether a choice is good.

Read down the left for the row firm’s action and across the top for the column firm’s action. Each cell shows `(row payoff, column payoff)`.

| Row / Column | Cooperate | Defect |
|---|---|---|
| Cooperate | `(3, 3)` | `(0, 5)` |
| Defect | `(5, 0)` | `(1, 1)` |

The function `dilemma r c` looks up row `r` and column `c`, in that order. For example, `dilemma false true` gives `(0, 5)`. Now reverse the roles. Only the row firm defects. What does each firm get, and does the row firm earn more?

Read `∃ pay : ℕ × ℕ` as “there is a pair of natural numbers called `pay`.” Its entries are `pay.1` and `pay.2`. The symbol `∧` means “and.” Supply the pair, show that it is the table entry, and prove that its first number exceeds its second."

/-- One of the two values of `Bool`. In `dilemma` it means cooperate. In a player index it names the row firm. Check what each input represents. -/
DefinitionDoc Bool.false as "false" insert "false"

/-- The other value of `Bool`. In `dilemma` it means defect. In a player index it names the column firm. -/
DefinitionDoc Bool.true as "true" insert "true"

/-- A table `u` takes a row action `r` and a column action `c`, both of type `Bool`. The result `u r c` is a pair of natural numbers. Its first entry pays the row player and its second pays the column player. -/
DefinitionDoc GT.Table as "Table" insert "Table"

/-- Cooperate with `false` or defect with `true`. Mutual cooperation pays `(3, 3)`, mutual defection pays `(1, 1)`, and a lone defector gets `5` while the other gets `0`. -/
DefinitionDoc GT.dilemma as "dilemma" insert "dilemma"

Statement : ∃ pay : ℕ × ℕ, dilemma true false = pay ∧ pay.1 > pay.2 := by
  Hint "Which cell has a defector in the row and a cooperator in the column? Read the row firm’s payoff first."
  Hint (hidden := true) "Use the bottom-left cell. Put its two numbers in parentheses. In `refine ⟨…, ?_⟩`, the pair replaces the dots and `?_` leaves the required facts to prove."
  Hint (hidden := true) "Try `refine ⟨(5, 0), ?_⟩`."
  refine ⟨(5, 0), ?_⟩
  Hint "The pair is chosen. The goal now joins a table lookup and a comparison with `∧`."
  Hint (hidden := true) "The tactic `constructor` separates an “and” into two goals. Lean works on the first one first."
  Hint (hidden := true) "Try `constructor`."
  constructor
  Hint "Check the table entry before comparing the payoffs."
  Hint (hidden := true) "Both inputs are known, so the lookup computes to the pair you supplied. The tactic `rfl` proves an equality when both sides compute to the same value."
  Hint (hidden := true) "Try `rfl`."
  rfl
  Hint "Only the comparison remains. Which two numbers do the projections select?"
  Hint (hidden := true) "The first projection gives `5` and the second gives `0`. Lean can check a numerical inequality by computation with `decide`."
  Hint (hidden := true) "Try `decide`."
  decide

Conclusion "The row firm earns more in this cell. To decide whether it wants to defect, we will also need to compare its own payoff across different cells."

NewTactic refine constructor rfl decide
NewDefinition Bool.false Bool.true GT.Table GT.dilemma
