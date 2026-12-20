import Game.Metadata

open GT

World "Bayesian"
Level 3
Title "The uninformed seller"

Introduction "Now take the seller’s point of view. The seller cannot see demand and must select one price. In `sellerProfit premium plan` the first argument is `true` for the premium price and `false` for standard. The second is the buyer’s complete strategy.

A sale earns two at the premium price or one at the standard price. No sale earns zero. The function adds the profit from each equally likely buyer type, giving twice the expected profit. If only the high type buys, prove that no alternative price improves on premium. Keep the buyer’s plan fixed because decisions are simultaneous."

/-- The sum `sellerProfit premium plan` counts the profit from `plan false` and `plan true`. Each sale earns two if `premium` is true and one otherwise. The sum is twice the expected profit because each type has probability one half. -/
DefinitionDoc GT.sellerProfit as "sellerProfit" insert "sellerProfit"

Statement (alternative : Bool) : sellerProfit alternative (fun t => t) ≤ sellerProfit true (fun t => t) := by
  Hint "Does changing price change how many types buy when the plan stays fixed?"
  Hint (hidden := true) "Check the two possible prices. The function `fun t => t` purchases only for high demand."
  Hint (hidden := true) "Try `cases alternative`."
  cases alternative
  Hint "One buyer type purchases at the standard price."
  Hint (hidden := true) "Compare the profit sums `0 + 1` and `0 + 2`."
  Hint (hidden := true) "Try `decide`."
  decide
  Hint "The alternative here is the premium price itself."
  Hint (hidden := true) "Both expected profits are equal."
  Hint (hidden := true) "Try `decide`."
  decide

NewDefinition GT.sellerProfit
