import Game.Doc.Chain

World "History"
Level 2

Title "An ancestry condition"

Introduction "Core can skip the explicit BIP30 check after the known BIP34 block until height 1,983,702. Test the cutoff on that ancestry."

open Bitcoin

Statement : enforce30 1983701 0 true = false ∧ enforce30 1983702 0 true = true := by
  Hint "The first height reaching the limit restores the explicit check."
  decide
