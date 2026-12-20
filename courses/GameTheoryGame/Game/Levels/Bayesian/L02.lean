import Game.Metadata

open GT

World "Bayesian"
Level 2
Title "Choose a contingent strategy"

Introduction "A buyer’s strategy may depend on private demand. Find a complete plan that maximizes expected payoff for each type against the premium price."

/-- For every buyer type, its prescribed action earns at least as much as each alternative at the premium price. -/
DefinitionDoc GT.informedBest as "informedBest" insert "informedBest"

Statement : ∃ plan, informedBest plan := by
  Hint "Try buying exactly when demand is high. Then check each type and both alternative choices."
  refine ⟨fun high => high, ?_⟩
  intro t a
  cases t <;> cases a <;> decide

NewDefinition GT.informedBest
