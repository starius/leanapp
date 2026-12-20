import Game.Metadata

open GT

World "Correlation"
Level 4
Title "Both players must obey"

Introduction "The column player reads the same law with coordinates reversed. Check the full pair of incentive conditions for this symmetric payoff table."

Statement : obey device ∧ obey (fun c r => device r c) := by
  Hint "Use `constructor` for the two players. For each one, check every recommendation and replacement."
  constructor
  · intro r a
    cases r <;> cases a <;> norm_num [device, meetPay]
  · intro c b
    cases c <;> cases b <;> norm_num [device, meetPay]

Conclusion "The mediator uses two outcomes with positive probability. Each player’s recommendation predicts the other player’s action, even though each individual recommendation is fair."
