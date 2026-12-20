import Game.Doc.Blocks

World "Connection"
Level 1

Title "Order changes availability"

Introduction "The second spend consumes the first output. In the forward order the fees are 300 and 100 satoshis. Show why reversing them fails."

open Bitcoin

Statement : feesOf [firstSpend, secondSpend] = some 400 ∧ feesOf [secondSpend, firstSpend] = none := by
  Hint "Use `decide +kernel`. The second spend needs an outpoint absent from the starting view."
  decide +kernel

NewDefinition Bitcoin.feesOf
