import Game.Metadata

open GT

World "Bayesian"
Level 3
Title "The uninformed seller"

Introduction "A sale earns the seller `2` at the premium price and `1` at the standard price. If only the high type buys, verify the seller’s best response. Keep the buyer’s plan fixed during a unilateral change."

/-- Twice the seller’s expected profit. Each equally likely buyer type contributes `2` for a premium sale or `1` for a standard sale, and zero for no sale. -/
DefinitionDoc GT.sellerProfit as "sellerProfit" insert "sellerProfit"

Statement (alternative : Bool) : sellerProfit alternative (fun t => t) ≤ sellerProfit true (fun t => t) := by
  Hint "The seller cannot condition on unobserved demand. Check its two possible prices."
  cases alternative <;> decide

NewDefinition GT.sellerProfit
