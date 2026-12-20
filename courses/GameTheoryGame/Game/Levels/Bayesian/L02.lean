import Game.Metadata

open GT

World "Bayesian"
Level 2
Title "Choose a contingent strategy"

Introduction "A buyer can condition the purchase decision on private demand. A strategy `plan : Bool → Bool` maps demand type to purchase decision. Both use `true`, but in the input it means high demand and in the output it means buy.

At the premium price, `informedBest plan` requires `interim t a ≤ interim t (plan t)` for every type `t` and alternative action `a`. Find a complete plan satisfying this condition. A high payoff for one type cannot excuse a poor decision for another."

/-- The plan takes a known demand type and returns a buy decision. For every type `t` and alternative `a`, the test is `interim t a ≤ interim t (plan t)` at the premium price. -/
DefinitionDoc GT.informedBest as "informedBest" insert "informedBest"

Statement : ∃ plan, informedBest plan := by
  Hint "Which demand type wanted to buy at the premium price?"
  Hint (hidden := true) "Buy exactly when demand is high. The identity function returns its Boolean input unchanged."
  Hint (hidden := true) "Try `refine ⟨fun high => high, ?_⟩`."
  refine ⟨fun high => high, ?_⟩
  Hint "Test each type using the information that buyer has."
  Hint (hidden := true) "Name the type before considering a deviation."
  Hint (hidden := true) "Try `intro t`."
  intro t
  Hint "The same type could either buy or decline."
  Hint (hidden := true) "Introduce a possible alternative action."
  Hint (hidden := true) "Try `intro a`."
  intro a
  Hint "The payoff from success differs by type."
  Hint (hidden := true) "Separate low and high demand."
  Hint (hidden := true) "Try `cases {t}`."
  cases t
  Hint "A low-demand buyer earns zero by declining and a negative average from buying."
  Hint (hidden := true) "Compare the plan with each choice of `{a}`."
  Hint (hidden := true) "Try `cases {a} <;> decide`."
  cases a <;> decide
  Hint "High demand changes the sign of the expected return from buying."
  Hint (hidden := true) "Check both alternatives for this type as well."
  Hint (hidden := true) "Try `cases {a} <;> decide`."
  cases a <;> decide

NewDefinition GT.informedBest
