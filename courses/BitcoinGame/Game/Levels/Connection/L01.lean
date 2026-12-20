import Game.Doc.Blocks

World "Connection"
Level 1

Title "Order changes availability"

Introduction "At height 200, `firstSpend` uses the earlier 5,000-sat coin and creates a 4,700-sat output. `secondSpend` uses that new output and creates one worth 4,600. Their authorizations are supplied or already checked.

| Spend | Remove → add | Fee |
|---|---|---|
| First | `⟨42, 0⟩ → ⟨107, 0⟩` | 300 |
| Second | `⟨107, 0⟩ → ⟨108, 0⟩` | 100 |

`feesOf spends` runs the list in order from `before` at height 200. It returns `some total` only if every update succeeds. Check that the forward order returns 400 and the reverse order fails."

open Bitcoin

Statement : feesOf [firstSpend, secondSpend] = some 400 ∧ feesOf [secondSpend, firstSpend] = none := by
  Hint (strict := true) "At the start the view contains only the coin at `⟨42, 0⟩`. Track when the second outpoint first appears."
  Hint (strict := true) (hidden := true) "Separate the forward and reverse traces."
  Hint (strict := true) (hidden := true) "Enter `constructor`."
  constructor
  Hint (strict := true) "The second input can find the output just created by the first spend. Add both fees."
  Hint (strict := true) (hidden := true) "The update includes a legacy script check. Evaluate the ordered trace with the kernel."
  Hint (strict := true) (hidden := true) "Enter `decide +kernel`."
  decide +kernel
  Hint (strict := true) "Running the second spend first requires an outpoint that is absent from the starting view."
  Hint (strict := true) (hidden := true) "Check the failure of the reversed list with the same kernel tactic."
  Hint (strict := true) (hidden := true) "Enter `decide +kernel`."
  decide +kernel

NewDefinition Bitcoin.feesOf Bitcoin.firstSpend Bitcoin.secondSpend
