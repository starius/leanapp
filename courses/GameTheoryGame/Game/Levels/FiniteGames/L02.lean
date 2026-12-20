import Game.Play

open GT

World "FiniteGames"
Level 2
Title "Find a losing reply"

Introduction "Fix one opening. If its row fails to win against every reply, identify a reply where the first player loses."

/-- A Boolean row that fails to win universally has a losing reply. -/
TheoremDoc losing_reply as "losing_reply" in "Strategies"

Statement losing_reply (row : Bool → Bool) (h : ¬ ∀ b, row b = true) : ∃ b, row b = false := by
  Hint "Check the two entries with `cases e : row false` and `cases f : row true`. If both are true, contradict `h`."
  cases e : row false
  · exact ⟨false, e⟩
  · cases f : row true
    · exact ⟨true, f⟩
    · exact (h (by intro b; cases b <;> simp [e, f])).elim
