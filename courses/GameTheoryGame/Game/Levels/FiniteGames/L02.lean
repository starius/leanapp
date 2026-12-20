import Game.Play

open GT

World "FiniteGames"
Level 2
Title "Find a losing reply"

Introduction "Fix I’s opening and read across its two possible replies. Write `row b` for the result when II answers `b`. The assumption `h : ¬ ∀ b, row b = true` says that I does not win against every reply. It leaves open which column causes the loss.

Find a reply with result `false`. The tactic `cases e : row false` inspects the result in the first column and keeps an equation named `e` saying what that result was. We will need the equation to justify our chosen reply."

/-- If `h` rules out every entry of a fixed row being `true`, then `losing_reply row h` supplies a reply `b` with `row b = false`. -/
TheoremDoc losing_reply as "losing_reply" in "Strategies"

Statement losing_reply (row : Bool → Bool) (h : ¬ ∀ b, row b = true) : ∃ b, row b = false := by
  Hint (strict := true) "Which entry could immediately give II a winning reply?"
  Hint (strict := true) (hidden := true) "Inspect the result at reply `false` first, retaining its equation."
  Hint (strict := true) (hidden := true) "Try `cases e : row false`."
  cases e : row false
  Hint "The first reply already makes I lose."
  Hint (hidden := true) "Supply that reply and the equation `{e}` as evidence."
  Hint (hidden := true) "Try `exact ⟨false, {e}⟩`."
  exact ⟨false, e⟩
  Hint (strict := true) "The first reply wins for I. Only one column remains to inspect."
  Hint (strict := true) (hidden := true) "Split on the result at reply `true` and retain the new equation too."
  Hint (strict := true) (hidden := true) "Try `cases f : row true`."
  cases f : row true
  Hint "This time the second column gives a loss for I."
  Hint (hidden := true) "The reply `true` together with `{f}` proves the existential claim."
  Hint (hidden := true) "Try `exact ⟨true, {f}⟩`."
  exact ⟨true, f⟩
  Hint "Both entries now say I wins. Which assumption does that contradict?"
  Hint (hidden := true) "The expression `h ?_` gives a contradiction once we prove every entry true. The suffix `.elim` lets a contradiction settle the goal."
  Hint (hidden := true) "Try `refine (h ?_).elim`."
  refine (h ?_).elim
  Hint "To use the contradiction, justify that every reply wins for I."
  Hint (hidden := true) "Give an arbitrary reply a name."
  Hint (hidden := true) "Try `intro b`."
  intro b
  Hint "There are just the two entries already inspected."
  Hint (hidden := true) "Split the reply and use the saved equations to show that each result is `true`."
  Hint (hidden := true) "Try `cases {b} <;> simp [{e}, {f}]`."
  cases b <;> simp [e, f]
