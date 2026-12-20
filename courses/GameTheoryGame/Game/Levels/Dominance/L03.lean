import Game.Metadata

open GT

World "Dominance"
Level 3
Title "A tie matters"

Introduction "An investment pays `3` in high demand and `1` otherwise. Staying out always pays `1`. Prove weak dominance, a strict gain in one state and a tie in the other."

/-- Investment and high demand together pay `3`. All other cases pay `1`. -/
DefinitionDoc GT.weakChoice as "weakChoice" insert "weakChoice"

Statement : (∀ d, weakChoice false d ≤ weakChoice true d) ∧
    weakChoice false true < weakChoice true true ∧ weakChoice false false = weakChoice true false := by
  Hint "Separate the universal comparison from the two particular states. Use `intro d` and then `cases d`."
  constructor
  · intro d
    cases d <;> decide
  · constructor <;> decide

NewDefinition GT.weakChoice
