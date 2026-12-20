import Game.Play

open GT

World "InfiniteGames"
Level 2
Title "A counterstrategy for II"

Introduction "Change the payoff set. Now I wins just when the second number is zero. Since positions start at zero, this means `x 1 = 0`. Player II controls this position and wants to keep the run outside I’s payoff set.

In `follows true plan x` the flag `true` selects II. The strategy prescribes the move at every position `2*n + 1` from its past history. II’s turn number zero occurs at position one, after I has moved once. Give a plan that ensures `x 1 ≠ 0` for every possible opening."

Statement : ∃ plan, ∀ x, follows true plan x → x 1 ≠ 0 := by
  Hint "Which number could II always choose to avoid the losing value zero?"
  Hint (hidden := true) "Use a constant plan that returns one after any history."
  Hint (hidden := true) "Try `refine ⟨fun _ => 1, ?_⟩`."
  refine ⟨fun _ => 1, ?_⟩
  Hint "I’s opening may be any natural number."
  Hint (hidden := true) "Fix an arbitrary run before imposing II’s strategy."
  Hint (hidden := true) "Try `intro x`."
  intro x
  Hint "Only II’s moves are constrained by this plan."
  Hint (hidden := true) "Introduce the condition that the run follows II’s plan."
  Hint (hidden := true) "Try `intro h`."
  intro h
  Hint (strict := true) "Which of II’s turns determines the second number of the run?"
  Hint (strict := true) (hidden := true) "At turn zero, `2*0 + 1` is position one. Name the equation obtained from `{h} 0`."
  Hint (strict := true) (hidden := true) "Try `have first : {x} 1 = 1 := {h} 0`."
  have first : x 1 = 1 := h 0
  Hint "We now know exactly what number II played at position one."
  Hint (hidden := true) "Rewrite that entry of the run with `{first}`."
  Hint (hidden := true) "Try `rw [{first}]`."
  rw [first]
  Hint "Does the chosen number stay outside the winning condition for I?"
  Hint (hidden := true) "Check that one differs from zero."
  Hint (hidden := true) "Try `decide`."
  decide
