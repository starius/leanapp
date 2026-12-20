import Game.Metadata

open GT

World "Dominance"
Level 2
Title "Check the other incentive"

Introduction "A row comparison says nothing by itself about the column payoff. Verify strict dominance for the column firm, reading the second coordinate."

Statement : ∀ r, (dilemma r false).2 < (dilemma r true).2 := by
  Hint "Hold the row action fixed. Split on it and evaluate the two column payoffs."
  intro r
  cases r <;> decide
