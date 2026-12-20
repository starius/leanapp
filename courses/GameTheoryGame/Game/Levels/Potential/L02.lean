import Game.Metadata

open GT

World "Potential"
Level 2
Title "Improvement forces descent"

Introduction "Assume a switch strictly lowers the driver’s cost. Transfer the strict inequality through the potential identity."

Statement (old new phi psi : ℕ) (better : new < old) (tracks : psi + old = phi + new) : psi < phi := by
  Hint "Use `omega` on the cost comparison and the potential identity."
  omega
