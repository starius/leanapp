import Game.Metadata

open GT

World "PureNash"
Level 5
Title "Which meeting place?"

Introduction "In the battle of the sexes, both prefer meeting to missing each other. Check that both venues support equilibrium even though the two players rank them oppositely."

/-- Together at the first venue the players earn `(3,2)`. Together at the second they earn `(2,3)`. Separating pays zero to each. -/
DefinitionDoc GT.venues as "venues" insert "venues"

Statement : pureNash venues false false ∧ pureNash venues true true ∧
    (venues false false).1 > (venues true true).1 ∧ (venues false false).2 < (venues true true).2 := by
  Hint "Unfold the two best-response predicates. All remaining alternatives range over two values."
  unfold pureNash rowBest colBest
  decide

Conclusion "Equilibrium alone may leave a coordination problem unresolved."

NewDefinition GT.venues
