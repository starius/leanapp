import Game.Metadata

open GT

World "Minimax"
Level 2
Title "A guaranteed floor"

Introduction "Exhibit a valid row mixture guaranteeing at least zero, however the opponent randomizes."

Statement : ∃ p, prob p ∧ ∀ q, prob q → 0 ≤ pennies p q := by
  Hint "Try `1/2`. Check its two bounds, introduce the opponent and expand the payoff."
  refine ⟨1/2, ?_, ?_⟩
  · norm_num [prob]
  · intro q hq
    unfold pennies lottery
    linarith
