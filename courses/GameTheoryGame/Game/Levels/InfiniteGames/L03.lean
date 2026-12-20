import Game.Play

open GT

World "InfiniteGames"
Level 3
Title "One digit decides"

Introduction "A payoff set is open if a finite prefix certifies each winning run. Prove openness of the set of runs beginning with `7`. A prefix of length one is enough."

/-- Every winning run has a finite prefix such that all runs extending it are winning. The length of that prefix may depend on the run. -/
DefinitionDoc GT.openPayoff as "openPayoff" insert "openPayoff"

Statement : openPayoff (fun x => x 0 = 7) := by
  Hint "Choose the prefix length with `refine ⟨1, ?_⟩`. Apply the agreement hypothesis at position zero."
  intro x hx
  refine ⟨1, ?_⟩
  intro y agree
  rw [agree 0 (by decide)]
  exact hx

NewDefinition GT.openPayoff
