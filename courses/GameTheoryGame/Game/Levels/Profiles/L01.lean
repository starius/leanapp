import Game.Metadata

open GT

World "Profiles"
Level 1
Title "Who gets the five?"

Introduction "Two firms can cooperate (`false`) or defect (`true`). A lone defector earns `5` and its partner earns `0`. Find the payoff pair when only the row firm defects."

/-- The first choice in a two-action table. Its meaning depends on the game. -/
DefinitionDoc Bool.false as "false" insert "false"

/-- The second choice in a two-action table. Its meaning depends on the game. -/
DefinitionDoc Bool.true as "true" insert "true"

/-- A two-by-two payoff table. The inputs are the row and column choices. The outputs are their respective payoffs. -/
DefinitionDoc GT.Table as "Table" insert "Table"

/-- Cooperate with `false` or defect with `true`. Mutual cooperation pays `(3, 3)`, mutual defection pays `(1, 1)`, and a lone defector gets `5` while the other gets `0`. -/
DefinitionDoc GT.dilemma as "dilemma" insert "dilemma"

Statement : ∃ pay : ℕ × ℕ, dilemma true false = pay ∧ pay.1 > pay.2 := by
  Hint "Supply the ordered pair with `refine ⟨(5, 0), ?_⟩`. Try `constructor`, then `rfl` for the table entry and `decide` for the comparison."
  refine ⟨(5, 0), ?_⟩
  constructor
  · rfl
  · decide

NewTactic refine constructor rfl decide
NewDefinition Bool.false Bool.true GT.Table GT.dilemma
