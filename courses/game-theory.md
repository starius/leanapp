# Game Theory

An original Lean Offline course about incentives, strategic choices and
equilibrium, with **83 short proof exercises across 19 worlds**. The examples
start with two firms choosing whether to cooperate. They develop into lotteries,
sequential decisions, incomplete information and institutions that change
incentives. Supporting libraries stay behind the teaching interface.

Basic functions, cases, quantifiers and inequalities are useful prerequisites.
Probability and expected utility are introduced before mixed strategies.
Microeconomics is optional preparation, not a requirement to learn an API.

No prior game theory or other game is assumed. The opening payoff table explains
who chooses a row or column and whose payoff appears first. Later lessons
introduce each new representation and its arguments before using it. Brief Lean
reminders accompany early proof moves. At each authored proof checkpoint, an
initial conceptual hint is followed by two optional hints that move from a
method to a concrete next command, using the student's own binder names.

| World | Subject |
|---|---|
| Reading a game | Actions, profiles, payoffs and unilateral changes |
| Dominance and elimination | Strict/weak comparisons, ties and successive deletion |
| Mutual best responses | Pure Nash, coordination and welfare |
| Lotteries | Probability, expected utility and the importance of the utility scale |
| Mixing | Matching pennies and the uniform equilibrium of rock–paper–scissors |
| Minimax | Guaranteed payoffs, upper bounds and the value of a zero-sum game |
| Trees | Observations, contingent plans and backward induction |
| Bargaining | Credible continuation behavior, subgame perfection and an ultimatum game |
| Information | Chance, information sets and perfect recall (the absent-minded driver) |
| Repetition | Backward induction over a finite horizon, discounting and cooperation incentives |
| Bayesian games | Hidden types, beliefs and both players' incentives |
| Signaling | Education costs, Bayes’ rule and a separating perfect Bayesian equilibrium |
| Auctions | Second-price (Vickrey) payments and truthful bidding under stated rules |
| Correlation | Joint laws, recommendations, both-player obedience and the gain over independent fair coin flips |
| Cooperation and matching | Coalition constraints, marginal contributions and blocking pairs |
| Congestion and evolution | Potential differences, descent and a neutral mutant against the ESS test |
| From a fixed point to Nash | A conditional binary-game capstone connecting fixed points and equilibrium |
| Finite games | Win/lose strategies and a finite sequential determinacy result |
| Infinite games | Histories, strategies and prefix certificates for two open payoff sets |

These are concrete teaching models and carefully stated proofs. The capstone
does not prove the general fixed-point/existence theorem. The bonus worlds do
not assert unrestricted determinacy or switch Lean's foundations. They explain
the distinction between Nash stability and a winning strategy, and prepare for
a possible separate course on choice, determinacy and analysis.

The [coverage map](GameTheoryGame/coursecoverage.json) records the actual goals.
[Source provenance and licenses](GameTheoryGame/UPSTREAM.md) identify selected
mathematical material reused behind the lessons. APK and desktop WebAssembly
share the sources, translations, cover and catalog identity.
