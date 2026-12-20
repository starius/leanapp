import Game.Levels.Minimax.L01
import Game.Levels.Minimax.L02
import Game.Levels.Minimax.L03
import Game.Levels.Minimax.L04

World "Minimax"
Title "Security and minimax"
Introduction "In a zero-sum game, what can you guarantee without relying on your opponent to play a particular way? The row player wants a high payoff, so looks for a floor that holds against every column choice. The column player wants that same payoff low, so looks for a ceiling that holds against every row choice.

The best floor is the maximin. The lowest ceiling is the minimax. If a pair of strategies secures the same number from below and above, that number is the value of the game. We will verify both guarantees directly for matching pennies."
