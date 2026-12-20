import Game.Metadata

open GT

World "Trees"
Level 5
Title "An empty threat"

Introduction "Consider a different pair of plans. The entrant stays out and the incumbent would fight if entry occurred. In `entry false true` the threat is never carried out. Staying out pays `(1, 3)` whatever the incumbent promises.

Prove two facts that seem in tension. Neither player can gain by changing its entire plan alone, so the plans form a Nash equilibrium. Yet if entry actually occurred, fighting would pay the incumbent less than accommodation. This is an empty threat."

Statement : pureNash entry false true ∧ (entry true true).2 < (entry true false).2 := by
  Hint "Distinguish incentives before play begins from incentives after an unexpected entry."
  Hint (hidden := true) "Split the equilibrium claim from the strict payoff comparison."
  Hint (hidden := true) "Try `constructor`."
  constructor
  Hint "If the incumbent still plans to fight, what would an entrant get by entering? Can the incumbent alter the outcome while entry stays off the table?"
  Hint (hidden := true) "Expose both best-response tests, keeping the other plan fixed in each."
  Hint (hidden := true) "Try `unfold pureNash rowBest colBest`."
  unfold pureNash rowBest colBest
  Hint "The entrant would get zero by entering. The incumbent’s choice never takes effect if entry is avoided."
  Hint (hidden := true) "Check both players’ possible changes by computation."
  Hint (hidden := true) "Try `decide`."
  decide
  Hint "Now suppose entry has happened. Which action would the incumbent actually prefer?"
  Hint (hidden := true) "Its fighting payoff is `0` and its accommodation payoff is `2`."
  Hint (hidden := true) "Try `decide`."
  decide

Conclusion "A Nash equilibrium can rely on a promise that the player would prefer to break if called upon. The next world tests incentives at those later decisions too."
