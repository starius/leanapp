import Game.Metadata

open GT

World "Bayesian"
Level 1
Title "Condition on your own type"

Introduction "Fix the premium price. The function `typePay high buy good` has three different Boolean inputs. A `true` in the first means high demand, in the second means buy, and in the third means the product works. Declining always earns zero.

| Buyer if purchasing | Works | Fails |
|---|---|---|
| High demand | `5` | `-2` |
| Low demand | `1` | `-2` |

Once the buyer knows their type, only the performance is uncertain. The function `interim high buy` adds the two equally likely payoffs, giving twice the expected payoff at this price. Show that the high type prefers buying while the low type prefers declining."

/-- At the premium price, `typePay high buy good` is the buyer’s realized payoff. Declining earns zero. A working product earns `5` for high demand and `1` for low demand. A failure costs either buyer `2`. -/
DefinitionDoc GT.typePay as "typePay" insert "typePay"

/-- The sum `typePay high buy true + typePay high buy false` equals twice the buyer’s expected payoff given the buyer’s type at the premium price. Only performance is averaged out. -/
DefinitionDoc GT.interim as "interim" insert "interim"

Statement : interim true false < interim true true ∧ interim false true < interim false false := by
  Hint "Which input describes information the buyer already knows? Keep it fixed when comparing buy and decline."
  Hint (hidden := true) "Split the high-type comparison from the low-type comparison."
  Hint (hidden := true) "Try `constructor`."
  constructor
  Hint "With high demand, does the gain from a working product cover the possible loss?"
  Hint (hidden := true) "Compare declining for zero with buying for a doubled expectation of `5 + (-2)`."
  Hint (hidden := true) "Try `decide`."
  decide
  Hint "Repeat this calculation using the low-demand buyer’s success payoff."
  Hint (hidden := true) "Compare `1 + (-2)` for a purchase with zero for declining."
  Hint (hidden := true) "Try `decide`."
  decide

NewDefinition GT.typePay GT.interim
