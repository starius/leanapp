import Game.Metadata

open GT

World "Dominance"
Level 5
Title "A second deletion"

Introduction "The first row always pays the row player strictly more, so a row player who maximizes payoff never chooses the second row. Remove that row. In the smaller game only `(3, 2)` and `(2, 0)` remain.

The hypothesis `survives : r = false` records that the row survived deletion. Use it to show that the column player now strictly prefers its first action. Compare the second entries, keeping the surviving row fixed."

Statement (r : Bool) (survives : r = false) : (eliminate r true).2 < (eliminate r false).2 := by
  Hint "Which row does the hypothesis leave in play?"
  Hint (hidden := true) "The tactic `rw [survives]` replaces `r` by the equal value `false` in the goal."
  Hint (hidden := true) "Try `rw [survives]`."
  rw [survives]
  Hint "Only one comparison remains on the surviving row."
  Hint (hidden := true) "The column player earns `0` on the right and `2` on the left."
  Hint (hidden := true) "Try `decide`."
  decide

Conclusion "After the second row is deleted, the column player strictly prefers the first column. Delete the second column too: only the first row with the first column, paying `(3, 2)`, survives. The column player had no strictly dominant action in the original game. Iterated elimination worked only because the first deletion changed which comparisons remained."

NewTactic rw
