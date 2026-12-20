import Game.Metadata

open GT

World "Mixing"
Level 5
Title "Three hands instead of two"

Introduction "In rock–paper–scissors a uniform opponent plays each hand with probability `1/3`. Sum the scores against the three hands. Dividing this sum by three gives the expected payoff."

/-- A hand in rock–paper–scissors is `Hand.rock`, `Hand.paper` or `Hand.scissors`. -/
DefinitionDoc GT.Hand as "Hand" insert "Hand"

/-- A win pays `1`, a loss pays `-1`, and a tie pays `0` to the first hand. -/
DefinitionDoc GT.handScore as "handScore" insert "handScore"

Statement (a : Hand) : handScore a .rock + handScore a .paper + handScore a .scissors = 0 := by
  Hint "Split on the chosen hand. In each case there is one win, one loss and one tie."
  cases a <;> decide

NewDefinition GT.Hand GT.handScore
