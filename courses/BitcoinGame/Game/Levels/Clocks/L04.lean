import Game.Doc.Blocks

World "Clocks"
Level 4

Title "Units of 512 seconds"

Introduction "Bit 22 selects time units. With two units, compare the parent median with the median just before the coin was created, here 1,000."

open Bitcoin

Statement : oldEnough true 2 0x400002 200 1000 250 2023 = false ∧ oldEnough true 2 0x400002 200 1000 250 2024 = true := by
  Hint "The delay in seconds is `2 * 512`."
  decide
