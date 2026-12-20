import Game.Metadata

open GT

World "Profiles"
Level 4
Title "Incentive versus total payoff"

Introduction "Both firms keep their agreement, so the starting pair is `dilemma false false = (3, 3)`. Suppose the column firm sticks to cooperation. Can the row firm increase its own payoff while reducing the sum of the two payoffs?

Find a row action `a`. In the first inequality compare the row firm’s new payoff, `(dilemma a false).1`, with its old one. In the second compare the new total with the old total. Here both payoffs measure earnings in the same unit, so adding them is meaningful."

Statement : ∃ a, (dilemma a false).1 > (dilemma false false).1 ∧
    (dilemma a false).1 + (dilemma a false).2 < (dilemma false false).1 + (dilemma false false).2 := by
  Hint "Keeping the same action would leave both numbers unchanged. Which other action can the row firm choose?"
  Hint (hidden := true) "Defection is `true`. This time the witness is a single action, not a pair of earnings."
  Hint (hidden := true) "Try `refine ⟨true, ?_⟩`."
  refine ⟨true, ?_⟩
  Hint "Check the private gain and the change in combined earnings separately."
  Hint (hidden := true) "Each side of `∧` asks for one strict inequality."
  Hint (hidden := true) "Try `constructor`."
  constructor
  Hint "Only the first entry matters for the row firm’s incentive."
  Hint (hidden := true) "Compare `5` after the change with `3` before it."
  Hint (hidden := true) "Try `decide`."
  decide
  Hint "Now count the effect on both firms."
  Hint (hidden := true) "The comparison reduces to `5 + 0 < 3 + 3`."
  Hint (hidden := true) "Try `decide`."
  decide

Conclusion "The row firm gains two units while the other loses three. Their combined earnings fall by one. If the payoffs only ranked outcomes, adding the ranks would not measure a joint gain or loss."
