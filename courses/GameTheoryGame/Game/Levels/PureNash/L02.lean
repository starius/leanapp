import Game.Metadata

open GT

World "PureNash"
Level 2
Title "Equilibrium in the full game"

Introduction "The two inequalities also describe equilibrium when the players are represented by the two player indices. Use the equivalence `strategic_iff` to check every unilateral change in that representation."

/-- A strategic game with two players. Each chooses a Boolean, and the table supplies the utility of each player at the joint profile. -/
DefinitionDoc GT.strategic as "strategic" insert "strategic"

Statement : IsNashEquilibrium (strategic dilemma) (profile true true) := by
  Hint "Rewrite with `rw [strategic_iff]` and check each of the two best-response tests."
  rw [strategic_iff]
  constructor
  · intro a
    cases a <;> decide
  · intro b
    cases b <;> decide

NewDefinition GT.strategic
NewTheorem GT.strategic_iff
