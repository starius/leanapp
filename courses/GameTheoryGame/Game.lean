import Game.Levels.Profiles
import Game.Levels.Dominance
import Game.Levels.PureNash
import Game.Levels.Lotteries
import Game.Levels.Mixing
import Game.Levels.Minimax
import Game.Levels.Trees
import Game.Levels.Bargaining
import Game.Levels.Information
import Game.Levels.Repetition
import Game.Levels.Bayesian
import Game.Levels.Signaling
import Game.Levels.Auctions
import Game.Levels.Correlation
import Game.Levels.Coalitions
import Game.Levels.Potential
import Game.Levels.Existence
import Game.Levels.FiniteGames
import Game.Levels.InfiniteGames

Title "Game Theory"

Introduction "Two firms can both earn more by cooperating. Why might each still walk away from the deal? Game theory studies choices whose consequences depend on what others do. Start by reading a table, then ask how the incentives change when players can observe, randomize or repeat their choices."

Info "No prior game theory is needed. Bring basic Lean and arithmetic. We review the proof moves as we go. Open a name in the inventory to read its meaning, and request another hint for a more concrete step. Start with Reading a game. After bargaining, the bonus branch explores winning strategies. The main path ends with the link from a fixed point to equilibrium."

Languages "en"
CaptionShort "Strategies, incentives and equilibrium"
CaptionLong "Test a profitable deviation, solve a bargaining game and check the incentives behind auctions and private recommendations."

Dependency Profiles → Dominance → PureNash → Lotteries → Mixing → Minimax → Trees → Bargaining → Information → Repetition → Bayesian → Signaling → Auctions → Correlation → Coalitions → Potential → Existence
Dependency Bargaining → FiniteGames → InfiniteGames

run_cmd do
  "Nash".markForTranslation
  "Strategies".markForTranslation

MakeGame
