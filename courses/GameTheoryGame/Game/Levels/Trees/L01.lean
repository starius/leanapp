import Game.Metadata

open GT

World "Trees"
Level 1
Title "See the coin first"

Introduction "Let the row player show a face first. The column player sees it and wants a mismatch. This time the second player’s strategy can react to the observation.

In `plan : Bool → Bool` the input is the observed row face and the output is the column reply. The goal asks for one function whose reply differs from the observed face for every `r`. You may choose different replies after different observations."

Statement : ∃ plan : Bool → Bool, ∀ r, r ≠ plan r := by
  Hint "What rule works whether you see heads or tails?"
  Hint (hidden := true) "In Lean, `fun r => ...` is a function that takes input `r`. Use Boolean negation to return the opposite face."
  Hint (hidden := true) "Try `refine ⟨fun r => !r, ?_⟩`."
  refine ⟨fun r => !r, ?_⟩
  Hint "Your function must succeed after either possible opening."
  Hint (hidden := true) "Introduce an arbitrary row face."
  Hint (hidden := true) "Try `intro r`."
  intro r
  Hint "Does the rule ever echo its input?"
  Hint (hidden := true) "Split on `{r}` and check both inequalities."
  Hint (hidden := true) "Try `cases {r} <;> decide`."
  cases r <;> decide
