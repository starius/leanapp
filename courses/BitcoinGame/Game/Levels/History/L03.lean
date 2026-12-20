import Game.Doc.Chain

World "History"
Level 3

Title "Switch the time source"

Introduction "Which timestamp should a node compare with an absolute time lock? At mainnet height 419,328, BIP113 changed the reference from the candidate block’s own time to the median time past of its parent.

`clockAt height blockTime parentMedian` selects the reference. For example, if the proposed time is 900 and the parent median is 850, the two eras select 900 and 850 respectively.

Prove the switch at heights 419,327 and 419,328 for arbitrary times `t` and `median`. Even when those times are equal, the rule still selects the appropriate source."

open Bitcoin

Statement (t median : Nat) : clockAt 419327 t median = t ∧ clockAt 419328 t median = median := by
  Hint (strict := true) "The height determines which value the function returns. The values of the two clocks can remain unknown."
  Hint (strict := true) (hidden := true) "Split the two heights into independent goals."
  Hint (strict := true) (hidden := true) "Enter `constructor`."
  constructor
  Hint (strict := true) "Height 419,327 comes before the change. The selected expression should be the block time."
  Hint (strict := true) (hidden := true) "The condition computes from the known height, leaving the same variable on both sides."
  Hint (strict := true) (hidden := true) "Enter `rfl`."
  rfl
  Hint (strict := true) "At 419,328 the median is already the reference."
  Hint (strict := true) (hidden := true) "Reduce the selection at the activation height by reflexivity."
  Hint (strict := true) (hidden := true) "Enter `rfl`."
  rfl

NewDefinition Bitcoin.clockAt
