import Game.Play

open GT

World "InfiniteGames"
Level 2
Title "A counterstrategy for II"

Introduction "Now I wins if the second digit is zero. Give II a plan that avoids this payoff set after every possible opening."

Statement : ∃ plan, ∀ x, follows true plan x → x 1 ≠ 0 := by
  Hint "Let II always play one. Use `h 0` for II’s first turn, which occurs at position one."
  refine ⟨fun _ => 1, ?_⟩
  intro x h
  have first : x 1 = 1 := h 0
  rw [first]
  decide
