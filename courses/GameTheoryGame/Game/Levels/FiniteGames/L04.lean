import Game.Levels.FiniteGames.L02
import Game.Levels.FiniteGames.L03

open GT

World "FiniteGames"
Level 4
Title "Every two-move table is determined"

Introduction "Prove the dichotomy for an arbitrary Boolean payoff table. The first player either has a winning row or the second has a counterstrategy."

Statement (win : Bool → Bool → Bool) : firstCan win ∨ secondCan win := by
  Hint "Split with `by_cases h : firstCan win`. If no opening wins, combine `assemble_replies` and `losing_reply`."
  by_cases h : firstCan win
  · left
    exact h
  · right
    apply assemble_replies
    intro a
    apply losing_reply
    intro wins
    exact h ⟨a, wins⟩

Conclusion "Only two replies were selected here. Neither an axiom choosing from arbitrary families nor an axiom about infinite games is needed."

NewTheorem losing_reply assemble_replies
