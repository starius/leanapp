import Game.Metadata

open GT

World "PureNash"
Level 5
Title "Which meeting place?"

Introduction "Two friends choose a venue without communicating. In the table `venues`, meeting at the first venue (`false`) pays `(3, 2)`. Meeting at the second (`true`) pays `(2, 3)`. Missing each other pays `(0, 0)`.

Show that either meeting is an equilibrium, then check that the friends disagree about which is better. This coordination problem is often called the battle of the sexes."

/-- Together at the first venue the players earn `(3,2)`. Together at the second they earn `(2,3)`. Separating pays zero to each. -/
DefinitionDoc GT.venues as "venues" insert "venues"

Statement : pureNash venues false false ∧ pureNash venues true true ∧
    (venues false false).1 > (venues true true).1 ∧ (venues false false).2 < (venues true true).2 := by
  Hint "First check whether either friend wants to leave the first venue alone."
  Hint (hidden := true) "Separate the first equilibrium from the other three claims."
  Hint (hidden := true) "Try `constructor`."
  constructor
  Hint "A unilateral move away from a meeting causes a mismatch."
  Hint (hidden := true) "Expand the equilibrium and both best-response definitions."
  Hint (hidden := true) "Try `unfold pureNash rowBest colBest`."
  unfold pureNash rowBest colBest
  Hint "Each friend gets a positive payoff here, but zero if they leave alone."
  Hint (hidden := true) "All alternatives are Boolean, so Lean can check the finite comparison."
  Hint (hidden := true) "Try `decide`."
  decide
  Hint "Repeat the stability test at the other venue before comparing preferences."
  Hint (hidden := true) "Split off the second equilibrium."
  Hint (hidden := true) "Try `constructor`."
  constructor
  Hint "What would either friend get by leaving the second meeting?"
  Hint (hidden := true) "Expose the alternatives as inequalities."
  Hint (hidden := true) "Try `unfold pureNash rowBest colBest`."
  unfold pureNash rowBest colBest
  Hint "Neither friend benefits from missing the other."
  Hint (hidden := true) "Check both players’ alternatives by computation."
  Hint (hidden := true) "Try `decide`."
  decide
  Hint "Equilibrium asks whether someone would leave alone. Now compare the two meetings themselves."
  Hint (hidden := true) "Split the two friends’ strict preferences."
  Hint (hidden := true) "Try `constructor`."
  constructor
  Hint "The row friend prefers the first venue."
  Hint (hidden := true) "Compare first coordinates `3 > 2`."
  Hint (hidden := true) "Try `decide`."
  decide
  Hint "The column friend prefers the second venue."
  Hint (hidden := true) "Compare second coordinates `2 < 3`."
  Hint (hidden := true) "Try `decide`."
  decide

Conclusion "Equilibrium alone may leave a coordination problem unresolved."

NewDefinition GT.venues
