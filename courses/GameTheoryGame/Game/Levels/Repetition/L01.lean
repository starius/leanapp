import Game.Metadata

open GT

World "Repetition"
Level 1
Title "The last round"

Introduction "In the last round of a known finite relationship, no future punishment is possible. Show that defection is strictly better against either action."

/-- The row firm’s payoff in one round of the prisoner’s dilemma. Defection is `true`. -/
DefinitionDoc GT.stageScore as "stageScore" insert "stageScore"

Statement (b : Bool) : stageScore false b < stageScore true b := by
  Hint "Check both possible actions of the opponent. The earlier history cannot change this final payoff table."
  cases b <;> decide

NewDefinition GT.stageScore
