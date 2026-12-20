import Game.Levels.FiniteGames.L01
import Game.Levels.FiniteGames.L02
import Game.Levels.FiniteGames.L03
import Game.Levels.FiniteGames.L04

World "FiniteGames"
Title "Bonus · Who can force a win?"
Introduction "In this branch exactly one player wins, and both players see every move already made. Player I chooses a bit `a`. Player II observes it and answers with a bit `b`. A bit is one of the two values `false` and `true`. The table entry `win a b` is `true` when I wins and `false` when II wins.

For example, suppose I wins when the bits differ. Neither opening always wins, but II can copy whichever bit I plays. Copying is a strategy because it specifies a response to every possible opening.

A winning strategy guarantees victory against every legal reply. A game is determined if one player has such a strategy. Nash equilibrium asks a different question about a specified profile of strategies. Could either player do better by changing their own strategy alone?"
