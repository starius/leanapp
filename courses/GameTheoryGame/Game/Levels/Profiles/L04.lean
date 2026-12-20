import Game.Metadata

open GT

World "Profiles"
Level 4
Title "Incentive versus total payoff"

Introduction "At mutual cooperation each firm gets `3`. Show that one firm can gain while the sum falls. Here the payoffs use a common monetary unit, so their sum has an economic interpretation."

Statement : ∃ a, (dilemma a false).1 > (dilemma false false).1 ∧
    (dilemma a false).1 + (dilemma a false).2 < (dilemma false false).1 + (dilemma false false).2 := by
  Hint "Choose the row deviation. Compare the new total `5 + 0` with `3 + 3`."
  refine ⟨true, ?_⟩
  constructor <;> decide

Conclusion "A larger payoff for one player need not raise total welfare. Adding arbitrary ordinal rankings would have no such interpretation."
