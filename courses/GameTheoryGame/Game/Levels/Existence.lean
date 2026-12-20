import Game.Levels.Existence.L01
import Game.Levels.Existence.L02
import Game.Levels.Existence.L03
import Game.Levels.Existence.L04
import Game.Levels.Existence.L05

World "Existence"
Title "From a fixed point to Nash"
Introduction "Why should a finite game have a mixed Nash equilibrium at all? A standard proof constructs a rule that nudges a strategy toward actions with higher payoffs. A fixed point of a rule is an input the rule leaves unchanged. The proof has to explain both why such a point exists and why it is an equilibrium.

A mixed strategy is a vector of nonnegative probabilities adding to one, called a point of the probability simplex. For two actions it is enough to specify one probability `p` in the interval from zero to one. The other probability is `1 - p`. With two such players the pair of probabilities lies in a square.

Brouwer’s fixed-point theorem ensures a continuous map from that square to itself has a fixed point. Continuity means that small changes in inputs cause only small changes in outputs. We will study the adjustment formula and prove the incentive conclusion given a fixed point. We do not prove Brouwer’s theorem or construct the point here."
