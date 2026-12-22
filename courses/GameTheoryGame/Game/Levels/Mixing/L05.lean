import Game.Metadata

open GT

World "Mixing"
Level 5
Title "Three hands instead of two"

Introduction "In rock–paper–scissors, rock beats scissors, scissors beats paper, and paper beats rock. The type `Hand` has exactly these three choices. The notation `.rock` is short for `Hand.rock` when the type is clear.

For a fixed hand `a`, `handScore a b` gives `1` for winning against `b`, `-1` for losing and `0` for a tie. A uniform opponent uses each hand with probability `1/3`. Prove that the three scores sum to zero. Dividing by three then gives expected payoff zero for every pure hand."

/-- A hand in rock–paper–scissors is `Hand.rock`, `Hand.paper` or `Hand.scissors`. -/
DefinitionDoc GT.Hand as "Hand" insert "Hand"

/-- A win pays `1`, a loss pays `-1`, and a tie pays `0` to the first hand. -/
DefinitionDoc GT.handScore as "handScore" insert "handScore"

Statement (a : Hand) : handScore a .rock + handScore a .paper + handScore a .scissors = 0 := by
  Hint "Which three hands must be checked to cover every pure choice?"
  Hint (hidden := true) "Split on `a`. Lean follows the declaration order rock, paper, scissors."
  Hint (hidden := true) "Try `cases a`."
  cases a
  Hint "Rock ties rock, loses to paper and beats scissors."
  Hint (hidden := true) "Add `0 + (-1) + 1`."
  Hint (hidden := true) "Try `decide`."
  decide
  Hint "Paper beats rock and loses to scissors."
  Hint (hidden := true) "Add `1 + 0 + (-1)`."
  Hint (hidden := true) "Try `decide`."
  decide
  Hint "Scissors loses to rock and beats paper."
  Hint (hidden := true) "Add `(-1) + 1 + 0`."
  Hint (hidden := true) "Try `decide`."
  decide

Conclusion "Against a uniform opponent every hand earns zero on average, so every mixture earns zero as well. No strategy earns more than the uniform mixture itself, which makes it a best response. The game is symmetric, so the same calculation works for the other player. Hence both players mixing uniformly is a mixed Nash equilibrium of rock–paper–scissors."

NewDefinition GT.Hand GT.handScore
