import Game.Metadata

open GT

World "PureNash"
Level 3
Title "A Pareto improvement"

Introduction "A Pareto improvement makes at least one person better off and leaves everyone else at least as well off. Here look for something stronger. Can both firms earn strictly more than the `1` each receives at mutual defection?

The two witnesses in `∃ r c` choose a new row and a new column. Each inequality compares a single firm’s old and new payoff. Both actions may change together, which the equilibrium test never allowed."

Statement : ∃ r c, (dilemma true true).1 < (dilemma r c).1 ∧
    (dilemma true true).2 < (dilemma r c).2 := by
  Hint "Which cell puts both earnings above one?"
  Hint (hidden := true) "Mutual cooperation pays `(3, 3)`. Give the row action and then the column action as two witnesses."
  Hint (hidden := true) "Try `refine ⟨false, false, ?_⟩`."
  refine ⟨false, false, ?_⟩
  Hint "Both firms must benefit from this joint change."
  Hint (hidden := true) "Make a goal for each payoff comparison."
  Hint (hidden := true) "Try `constructor`."
  constructor
  Hint "Compare the first entries of the old and new cells."
  Hint (hidden := true) "The row firm’s payoff rises from `1` to `3`."
  Hint (hidden := true) "Try `decide`."
  decide
  Hint "Compare the second entries of the same cells."
  Hint (hidden := true) "The column firm gains too."
  Hint (hidden := true) "Try `decide`."
  decide

Conclusion "A stable outcome can be Pareto inefficient: both players would prefer another outcome. The difficulty is that each player could gain by breaking the agreement to cooperate."
