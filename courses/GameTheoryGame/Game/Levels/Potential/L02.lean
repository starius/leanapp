import Game.Metadata

open GT

World "Potential"
Level 2
Title "Improvement forces descent"

Introduction "Now forget the particular road labels. Write `old` and `new` for one driver’s costs before and after a move, and `phi` and `psi` for the corresponding potentials.

The assumption `better` says the driver improves strictly. The equation `tracks` is the exact potential identity from the last level. Prove `psi < phi`. This explains how a private improvement forces a change in a single number attached to the whole profile."

Statement (old new phi psi : ℕ) (better : new < old) (tracks : psi + old = phi + new) : psi < phi := by
  Hint "If the left side of `psi + old = phi + new` has the larger cost term, which potential term must be smaller?"
  Hint (hidden := true) "Combine the equality with `new < old` using natural-number arithmetic."
  Hint (hidden := true) "Try `omega`."
  omega
