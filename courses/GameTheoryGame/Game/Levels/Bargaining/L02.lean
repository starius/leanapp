import Game.Metadata

open GT

World "Bargaining"
Level 2
Title "The credible outcome"

Introduction "Let `e` be the entrant’s decision and `f` the incumbent’s reply if entry occurs. Staying out gives `(1, 3)`, entering with accommodation gives `(2, 2)` and entering with a fight gives `(0, 0)`.

Show that `entrySPE e f` holds exactly when the entrant enters and the incumbent accommodates. The right side `e = true ∧ f = false` describes both parts of that plan. Checking the equivalence rules out every other plan too."

Statement (e f : Bool) : entrySPE e f ↔ e = true ∧ f = false := by
  Hint "Work backward from the incumbent’s response. Given that response, what should the entrant do?"
  Hint (hidden := true) "Expose the test at the root and the extra best-response test after entry."
  Hint (hidden := true) "Try `unfold entrySPE pureNash rowBest colBest`."
  unfold entrySPE pureNash rowBest colBest
  Hint "Two possible actions at the root leave two response plans each."
  Hint (hidden := true) "Split on the entrant’s action."
  Hint (hidden := true) "Try `cases e`."
  cases e
  Hint "Can staying out survive both tests under either threat or accommodation?"
  Hint (hidden := true) "If the incumbent would fight, its continuation fails. If it would accommodate, entry is better."
  Hint (hidden := true) "Try `cases f <;> decide`."
  cases f <;> decide
  Hint "When the entrant enters, only one response is optimal for the incumbent."
  Hint (hidden := true) "Check the equivalence for both values of `f`."
  Hint (hidden := true) "Try `cases f <;> decide`."
  cases f <;> decide
