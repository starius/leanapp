import Game.Doc.Script

World "Spending"
Level 6

Title "A stricter conditional"

Introduction "Tapscript requires the input to `IF` to be empty or exactly the byte 1. Test the same program on the truthy byte 2 under both rule sets."

open Bitcoin

Statement : execute [99,82,103,83,104] [[2]] = .ok [[2]] ∧ tapIf [2] = .error .tapscriptMinimalIf := by
  Hint "The legacy branch uses truthiness. The tapscript branch also checks the encoding."
  decide +kernel
