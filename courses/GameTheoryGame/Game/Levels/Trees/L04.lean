import Game.Metadata

open GT

World "Trees"
Level 4
Title "Work back to the root"

Introduction "Work back to the entrant’s initial choice. The incumbent’s plan is to accommodate entry, represented by `false` in the second argument of `entry`. Entering then gives the entrant `2` and staying out gives `1`.

The goal `rowBest entry true false` says that entering is a best response to this plan. Hold the later decision fixed while comparing the entrant’s alternatives."

Statement : rowBest entry true false := by
  Hint "Which player chooses at the root?"
  Hint (hidden := true) "Introduce a possible alternative action for the entrant."
  Hint (hidden := true) "Try `intro a`."
  intro a
  Hint "The entrant can stay out or enter. Only the first payoff matters here."
  Hint (hidden := true) "Check that neither alternative beats the two units earned by entering."
  Hint (hidden := true) "Try `cases {a} <;> decide`."
  cases a <;> decide
