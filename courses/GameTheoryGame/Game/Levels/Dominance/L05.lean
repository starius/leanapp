import Game.Metadata

open GT

World "Dominance"
Level 5
Title "A second deletion"

Introduction "Once the dominated row is excluded, show that the first column strictly beats the second against every surviving row."

Statement (r : Bool) (survives : r = false) : (eliminate r true).2 < (eliminate r false).2 := by
  Hint "Use `rw [survives]` before evaluating the remaining payoffs."
  rw [survives]
  decide

Conclusion "Iterated elimination changes the comparison set. The column player had no strictly dominant action before the first deletion."

NewTactic rw
