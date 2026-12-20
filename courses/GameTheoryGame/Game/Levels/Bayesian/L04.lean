import Game.Metadata

open GT

World "Bayesian"
Level 4
Title "A Bayesian Nash equilibrium"

Introduction "At the standard price a purchase saves the buyer one unit in either performance state. Verify the proposed premium price and type-dependent purchasing plan as a pair of mutual best responses."

/-- The standard price saves the buyer one unit per purchase, adding `2` to the doubled payoff. The premium price gives `interim`. -/
DefinitionDoc GT.buyerValue as "buyerValue" insert "buyerValue"

/-- Each type maximizes its conditional payoff and the seller maximizes expected profit over the hidden types. Each player holds the other strategy fixed. -/
DefinitionDoc GT.bayesNash as "bayesNash" insert "bayesNash"

Statement : bayesNash (fun high => high) true := by
  Hint "Separate the tests with `constructor`. Introduce a type and a deviation in the first test, and only a price deviation in the second."
  constructor
  · intro t a
    cases t <;> cases a <;> decide
  · intro p
    cases p <;> decide

Conclusion "If the buyer observed the posted price before choosing, the plan would need a price argument. That change in timing would define another game."

NewDefinition GT.buyerValue GT.bayesNash
