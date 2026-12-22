import Game.Metadata

open GT

World "Mixing"
Level 1
Title "No safe pure pair"

Introduction "Let `r` and `c` be the two coin faces. They are Booleans, with `false` for heads and `true` for tails. The row player wants a match. The column player wants a mismatch.

Read `∨` as “or.” The left alternative exhibits a new row choice `a` that matches `c` when the old faces differed. The right exhibits a new column choice `b` that differs from `r` when the old faces matched. Prove that one player can always turn a loss into a win. Because the row player wins exactly when the faces match, this shows that at every pure pair one player can switch and win. So no pure pair is a Nash equilibrium."

/-- For a goal `P ∨ Q`, `left` leaves `P` to prove. -/
TacticDoc left

/-- For a goal `P ∨ Q`, `right` leaves `Q` to prove. -/
TacticDoc right

Statement (r c : Bool) : (∃ a, a = c ∧ r ≠ c) ∨ (∃ b, r ≠ b ∧ r = c) := by
  Hint (strict := true) "The identity of the losing player depends only on whether the faces agree."
  Hint (strict := true) (hidden := true) "Use `by_cases` to split on the equality. Name the evidence in each case `h`."
  Hint (strict := true) (hidden := true) "Try `by_cases h : r = c`."
  by_cases h : r = c
  Hint "The faces agree, so the column player loses. Which side of the “or” describes a column change?"
  Hint (hidden := true) "The tactic `right` chooses the second alternative."
  Hint (hidden := true) "Try `right`."
  right
  Hint "What face is guaranteed to differ from the row face?"
  Hint (hidden := true) "Boolean negation `!r` flips the face. Use `{h}` for the old match and leave just the mismatch to prove."
  Hint (hidden := true) "Try `refine ⟨!r, ?_, {h}⟩`."
  refine ⟨!r, ?_, h⟩
  Hint "A Boolean and its opposite differ in both cases."
  Hint (hidden := true) "Check each of the two values of `r`."
  Hint (hidden := true) "Try `cases r <;> decide`."
  cases r <;> decide
  Hint "In this case the sides differ. The row player loses."
  Hint (hidden := true) "Use `left` to choose the first alternative."
  Hint (hidden := true) "Try `left`."
  left
  Hint "How can the row player copy the opponent’s face?"
  Hint (hidden := true) "Give `c` as the new action, `rfl` as evidence that it matches, and `{h}` as evidence of the old mismatch. The tactic `exact` supplies the complete proof of this goal."
  Hint (hidden := true) "Try `exact ⟨c, rfl, {h}⟩`."
  exact ⟨c, rfl, h⟩

NewTactic by_cases exact left right
