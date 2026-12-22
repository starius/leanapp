import Game.Metadata

open GT

World "PureNash"
Level 2
Title "Equilibrium in the full game"

Introduction "We expressed equilibrium using one inequality for each firm. A definition that works with any number of players instead asks about one player index and one possible replacement at a time.

Here `strategic dilemma` uses our table as that game. In `profile true true` both actions are defection. The statement `IsNashEquilibrium` says that every player’s replacement earns at most their current payoff. The theorem `strategic_iff` says this is equivalent to the two tests you just used. Use it to prove the indexed condition."

/-- A strategic game with two players. Each chooses a Boolean, and the table supplies the utility of each player at the joint profile. -/
DefinitionDoc GT.strategic as "strategic" insert "strategic"

/-- `IsNashEquilibrium G σ` holds when, for every player `i` and every alternative strategy `s'` of that player, changing only `i`’s strategy to `s'` gives `i` a payoff no larger than at `σ`. -/
DefinitionDoc IsNashEquilibrium as "IsNashEquilibrium" insert "IsNashEquilibrium"

Statement : IsNashEquilibrium (strategic dilemma) (profile true true) := by
  Hint "A single indexed test should recover the two familiar best-response conditions."
  Hint (hidden := true) "An equivalence can rewrite the goal just like an equality. Use `strategic_iff` to switch descriptions."
  Hint (hidden := true) "Try `rw [strategic_iff]`."
  rw [strategic_iff]
  Hint "The goal is now the equilibrium test at mutual defection."
  Hint (hidden := true) "Separate the row and column incentives."
  Hint (hidden := true) "Try `constructor`."
  constructor
  Hint "Start with any replacement for the row firm."
  Hint (hidden := true) "Give its action a name."
  Hint (hidden := true) "Try `intro a`."
  intro a
  Hint "Either the row firm gets zero by switching or it gets one by staying."
  Hint (hidden := true) "The operator `<;>` runs the tactic on its right on every goal created by the tactic on its left. Use it to check both cases of `{a}` at once."
  Hint (hidden := true) "Try `cases {a} <;> decide`."
  cases a <;> decide
  Hint "Test the column firm in the same way."
  Hint (hidden := true) "Introduce an arbitrary column action."
  Hint (hidden := true) "Try `intro b`."
  intro b
  Hint "Both possible column actions earn at most one."
  Hint (hidden := true) "Split on `{b}` and compute both comparisons."
  Hint (hidden := true) "Try `cases {b} <;> decide`."
  cases b <;> decide

NewDefinition GT.strategic IsNashEquilibrium
NewTheorem GT.strategic_iff
