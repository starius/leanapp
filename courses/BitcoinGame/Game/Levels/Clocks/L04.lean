import Game.Doc.Blocks

World "Clocks"
Level 4

Title "Units of 512 seconds"

Introduction "When bit 22 is set, BIP68 measures age in units of **512 seconds**. In `0x400002`, the part `0x400000` selects time and the low 16 bits give two units.

The wait starts at the median time past of the block just **before** the coin’s block, supplied as `priorMTP`. The comparison uses the median ending at the candidate’s parent, `parentMTP`. For example, starting at 1,000 and waiting one unit requires a median of at least 1,512.

Here `oldEnough` receives birth height 200, starting median 1,000 and candidate height 250. Compare parent medians 2,023 and 2,024 for a two-unit wait. The height difference cannot decide a time-based lock."

open Bitcoin

Statement : oldEnough true 2 0x400002 200 1000 250 2023 = false ∧ oldEnough true 2 0x400002 200 1000 250 2024 = true := by
  Hint "Two units mean `2 * 512 = 1024` seconds. Add that to the starting median."
  Hint (hidden := true) "The earlier median misses the threshold by one second. The later median reaches it. Use the decision procedure on both comparisons."
  Hint (hidden := true) "Enter `decide`."
  decide
