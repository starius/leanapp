import Game.Doc.Script

World "Spending"
Level 5

Title "Key or script?"

Introduction "A Taproot spender may prove control of the output key directly or reveal an authorized alternative program. In the **key path**, one signature is left. In the **script path**, the last two items are a script and a control block that links it to the output. Earlier items can supply script arguments.

`tapPath items` classifies the witness items that remain **after** removing an optional final item called the **annex**. An empty list gives `.missing`.

For arbitrary byte strings `sig`, `code` and `control`, show how list length selects `.key` or `.script`. No signature or commitment has yet been verified."

open Bitcoin

Statement (sig code control : Bytes) : tapPath [sig] = .key ∧ tapPath [code,control] = .script := by
  Hint (strict := true) "The contents are unknown, but both lists have known shapes."
  Hint (strict := true) (hidden := true) "Split the two shape checks."
  Hint (strict := true) (hidden := true) "Enter `constructor`."
  constructor
  Hint (strict := true) "The one remaining item occupies the key-path signature position."
  Hint (strict := true) (hidden := true) "The classifier only needs the list constructor. `rfl` can reduce it without inspecting the bytes."
  Hint (strict := true) (hidden := true) "Enter `rfl`."
  rfl
  Hint (strict := true) "The two remaining items supply the script and control-block positions."
  Hint (strict := true) (hidden := true) "Compute the path for the two-item list."
  Hint (strict := true) (hidden := true) "Enter `rfl`."
  rfl

NewDefinition Bitcoin.tapPath
