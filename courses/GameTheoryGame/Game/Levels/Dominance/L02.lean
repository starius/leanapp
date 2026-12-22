import Game.Metadata

open GT

World "Dominance"
Level 2
Title "Check the other incentive"

Introduction "Now ask the same question for the column firm. A change by this firm alters the second input of `dilemma`. Its payoff is the second entry of the resulting pair. Keep the row action `r` the same on both sides.

Check that switching from cooperation to defection increases the column firm’s payoff for every row action. The previous level says nothing about the column firm, so its payoffs, the second entries, must be checked separately."

Statement : ∀ r, (dilemma r false).2 < (dilemma r true).2 := by
  Hint "What must remain fixed while the column firm compares its actions?"
  Hint (hidden := true) "Name the arbitrary row action before looking at either case."
  Hint (hidden := true) "Try `intro r`."
  intro r
  Hint "The row firm could cooperate or defect."
  Hint (hidden := true) "Split on the Boolean `{r}`."
  Hint (hidden := true) "Try `cases {r}`."
  cases r
  Hint "The row firm cooperates. Read across the top row, taking second entries."
  Hint (hidden := true) "Compare `3` with `5`."
  Hint (hidden := true) "Try `decide`."
  decide
  Hint "The row firm defects. Read the second entries in the bottom row."
  Hint (hidden := true) "Compare `0` with `1`."
  Hint (hidden := true) "Try `decide`."
  decide

Conclusion "Both firms have a strictly dominant action. Next we will see what changes when even one comparison is a tie."
