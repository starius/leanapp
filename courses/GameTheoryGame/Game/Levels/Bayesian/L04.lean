import Game.Metadata

open GT

World "Bayesian"
Level 4
Title "A Bayesian Nash equilibrium"

Introduction "A Bayesian Nash equilibrium requires each type of buyer to be best responding given what they know, and the uninformed seller to be best responding on average across types. Each side holds the other side’s strategy fixed.

The function `buyerValue premium high buy` extends `interim` to both prices. The standard price saves the buyer one unit per purchase in either performance state, so it adds two to the doubled payoff. The premium price leaves it unchanged.

Check `bayesNash plan premium` with the plan “buy exactly when demand is high” and a premium price. The buyer can change a purchase decision for a known type. The seller can change only the price."

/-- In `buyerValue premium high buy` the price, type and purchase decision are separate inputs. The premium price gives `interim high buy`. A standard-price purchase adds two to that doubled payoff. -/
DefinitionDoc GT.buyerValue as "buyerValue" insert "buyerValue"

/-- The condition `bayesNash plan premium` tests all purchase deviations separately for each type, then every seller price change against the unchanged plan. The seller averages over hidden demand. -/
DefinitionDoc GT.bayesNash as "bayesNash" insert "bayesNash"

Statement : bayesNash (fun high => high) true := by
  Hint "Which player can condition on demand? The two optimality checks quantify over different choices."
  Hint (hidden := true) "Split the buyer’s type-by-type test from the seller’s price test."
  Hint (hidden := true) "Try `constructor`."
  constructor
  Hint "Hold the premium price fixed and consider one type of buyer."
  Hint (hidden := true) "Introduce the buyer’s type."
  Hint (hidden := true) "Try `intro t`."
  intro t
  Hint "Ask whether changing the purchase decision can help this type."
  Hint (hidden := true) "Introduce an alternative purchase decision."
  Hint (hidden := true) "Try `intro a`."
  intro a
  Hint "Low demand favors declining and high demand favors buying."
  Hint (hidden := true) "Check both decisions for each type using the doubled payoff."
  Hint (hidden := true) "Try `cases {t} <;> cases {a} <;> decide`."
  cases t <;> cases a <;> decide
  Hint "The seller does not know the type. It compares a single alternative price with premium."
  Hint (hidden := true) "Give that alternative price a name."
  Hint (hidden := true) "Try `intro p`."
  intro p
  Hint "Keep the buyer’s complete plan fixed. In either case only the high type buys."
  Hint (hidden := true) "Compare profit at each possible price."
  Hint (hidden := true) "Try `cases {p} <;> decide`."
  cases p <;> decide

Conclusion "If the buyer observed the posted price before choosing, the plan would need a price argument. That change in timing would define another game."

NewDefinition GT.buyerValue GT.bayesNash
