import Game.Metadata

open GT

World "PureNash"
Level 4
Title "Stag hunt"

Introduction "Two hunters can pursue a stag together or each hunt a hare. In the table `assurance`, stag is `false` and hare is `true`. Each hare hunter earns `2` regardless. A stag hunter earns `4` with a partner and `0` alone.

Read `↔` as “if and only if.” Prove that a profile is a Nash equilibrium exactly when the choices match. This requires both showing that matching is stable and ruling out every mismatch. There are just four profiles."

/-- Two hunters can hunt stag together for `4` each. A lone stag hunter gets `0`. Hunting hare pays `2` regardless. -/
DefinitionDoc GT.assurance as "assurance" insert "assurance"

Statement (r c : Bool) : pureNash assurance r c ↔ r = c := by
  Hint "Think about a lone stag hunter. Which change can improve that hunter’s payoff?"
  Hint (hidden := true) "The tactic `unfold` replaces each named condition by its definition. Expose both best-response tests before checking the table."
  Hint (hidden := true) "Try `unfold pureNash rowBest colBest`."
  unfold pureNash rowBest colBest
  Hint "First split according to which animal the row hunter pursues."
  Hint (hidden := true) "The variable `r` is Boolean."
  Hint (hidden := true) "Try `cases r`."
  cases r
  Hint "If the row hunter pursues stag, the column hunter must join in for a stable outcome."
  Hint (hidden := true) "Split the column choice and evaluate both directions of each equivalence."
  Hint (hidden := true) "Try `cases c <;> decide`."
  cases c <;> decide
  Hint "If the row hunter pursues hare, joining a stag hunt alone would earn nothing."
  Hint (hidden := true) "Check the two possible column choices for this row too."
  Hint (hidden := true) "Try `cases c <;> decide`."
  cases c <;> decide

NewTactic unfold
NewDefinition GT.assurance
