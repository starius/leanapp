import Game.Play

open GT

World "FiniteGames"
Level 3
Title "Assemble a counterstrategy"

Introduction "Each opening has a defeating reply. Combine those two choices into one strategy that works after either observation."

/-- Defeating replies after both possible opening moves form a winning strategy for the second player. -/
TheoremDoc assemble_replies as "assemble_replies" in "Strategies"

Statement assemble_replies (win : Bool → Bool → Bool) (h : ∀ a, ∃ b, win a b = false) : secondCan win := by
  Hint "Obtain a witness from `h false` and another from `h true`. Build an if-then-else function and split on the observed bit."
  rcases h false with ⟨b, hb⟩
  rcases h true with ⟨c, hc⟩
  refine ⟨fun a => if a then c else b, ?_⟩
  intro a
  cases a
  · exact hb
  · exact hc
