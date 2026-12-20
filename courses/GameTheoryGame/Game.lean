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

Introduction "Two firms could both benefit by cooperating. Why would each still choose to defect? Start with a payoff table and find out what changes when players can observe, randomize or repeat their choices."

Info "An introductory university course. You will need elementary inequalities, fractions and basic Lean proofs with functions, cases and quantifiers. Microeconomics is useful preparation. Each game states its own rules. The equilibrium capstone proves what a fixed point implies for two actions and explains where an existence theorem is needed."

Languages "en"
CaptionShort "Strategies, incentives and equilibrium"
CaptionLong "Test a profitable deviation, solve a bargaining game and check the incentives behind auctions and private recommendations."

Dependency Profiles → Dominance → PureNash → Lotteries → Mixing → Minimax → Trees → Bargaining → Information → Repetition → Bayesian → Signaling → Auctions → Correlation → Coalitions → Potential → Existence
Dependency Bargaining → FiniteGames → InfiniteGames

run_cmd do
  "Nash".markForTranslation
  "Strategies".markForTranslation

MakeGame
