import Game.Metadata

open GT

World "Dominance"
Level 3
Title "A tie matters"

Introduction "A firm can stay out or invest before learning demand. In `weakChoice invest demand` the first Boolean is `true` for investing and the second is `true` for high demand. Staying out always pays `1`. Investing pays `3` under high demand and `1` under low demand.

The first claim says investment never pays less, using `≤` to allow a tie. The other two claims require a strict gain under high demand and equality under low demand. Together they explain why the dominance is weak rather than strict."

/-- In `weakChoice invest demand`, `true` in the first position means invest and `true` in the second means high demand. Only investing in high demand pays `3`. All other cases pay `1`. -/
DefinitionDoc GT.weakChoice as "weakChoice" insert "weakChoice"

Statement : (∀ d, weakChoice false d ≤ weakChoice true d) ∧
    weakChoice false true < weakChoice true true ∧ weakChoice false false = weakChoice true false := by
  Hint "Start with the claim that covers every demand state."
  Hint (hidden := true) "In `P ∧ Q ∧ R` the first split leaves `P` and the combined goal `Q ∧ R`."
  Hint (hidden := true) "Try `constructor`."
  constructor
  Hint "Demand is unknown before the investment."
  Hint (hidden := true) "Introduce a name for an arbitrary demand state."
  Hint (hidden := true) "Try `intro d`."
  intro d
  Hint "Low demand and high demand exhaust the states."
  Hint (hidden := true) "Split on `{d}` so the payoff rule can be evaluated."
  Hint (hidden := true) "Try `cases {d}`."
  cases d
  Hint "With low demand, is a tie enough for the weak inequality?"
  Hint (hidden := true) "Both actions pay `1` and `1 ≤ 1` is true."
  Hint (hidden := true) "Try `decide`."
  decide
  Hint "With high demand, compare the safe payoff with the investment return."
  Hint (hidden := true) "This case requires `1 ≤ 3`."
  Hint (hidden := true) "Try `decide`."
  decide
  Hint "The general comparison is proved. Two claims about specific states remain."
  Hint (hidden := true) "Separate the strict gain from the tie."
  Hint (hidden := true) "Try `constructor`."
  constructor
  Hint "In the first claim demand is high."
  Hint (hidden := true) "Compare `1 < 3`."
  Hint (hidden := true) "Try `decide`."
  decide
  Hint "In the last claim demand is low."
  Hint (hidden := true) "The two payoffs are equal."
  Hint (hidden := true) "Try `decide`."
  decide

NewDefinition GT.weakChoice
