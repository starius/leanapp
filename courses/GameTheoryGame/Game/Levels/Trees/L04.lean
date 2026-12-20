import Game.Metadata

open GT

World "Trees"
Level 4
Title "Work back to the root"

Introduction "Staying out pays the entrant `1`. Entry pays `2` if accommodated and `0` if fought. Show entry is optimal when the incumbent accommodates."

Statement : rowBest entry true false := by
  Hint "Fix an alternative entry decision and evaluate both possibilities."
  intro a
  cases a <;> decide
