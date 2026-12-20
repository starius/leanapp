import Game.Metadata

open GT

World "Correlation"
Level 2
Title "Correlation is visible"

Introduction "The first row and first column each have marginal probability one half. Prove that their joint probability differs from the product of those marginals."

Statement : device false false ≠ (device false false + device false true) *
    (device false false + device true false) := by
  Hint "Compute both marginal sums before multiplying them."
  norm_num [device]
