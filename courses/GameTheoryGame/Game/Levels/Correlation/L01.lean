import Game.Metadata

open GT

World "Correlation"
Level 1
Title "A joint law"

Introduction "Check that each of the four probabilities is nonnegative and that together they sum to one."

/-- The mediator assigns mass `1/2` to each matching pair and zero to both mismatches. -/
DefinitionDoc GT.device as "device" insert "device"

Statement : (∀ r c, 0 ≤ device r c) ∧
    device false false + device false true + device true false + device true true = 1 := by
  Hint "Split the two requirements. For nonnegativity introduce both indices and split on them. Simplify with `norm_num [device]`."
  constructor
  · intro r c
    cases r <;> cases c <;> norm_num [device]
  · norm_num [device]

NewDefinition GT.device
