import Game.Doc.Script

World "Spending"
Level 6

Title "A stricter conditional"

Introduction "**Tapscript** (BIP342) is a script language for the Taproot script path. Its `IF` condition must be encoded minimally. The empty item means false and `[1]` means true. An item such as `[2]` is truthy under the legacy rule but is forbidden as a Tapscript condition.

`tapIf item` runs the earlier *if true push 2, else push 3* example under Tapscript, starting with just `item`. It assumes the surrounding spend checks have already selected this language.

Compare legacy `execute` on `[[2]]` with `tapIf [2]`. Establish the normal stack in one case and the specific `.tapscriptMinimalIf` error in the other."

open Bitcoin

Statement : execute [99,82,103,83,104] [[2]] = .ok [[2]] ∧ tapIf [2] = .error .tapscriptMinimalIf := by
  Hint (strict := true) "First interpret the item with ordinary truth rules. Then ask whether that same encoding is permitted in Tapscript."
  Hint (strict := true) (hidden := true) "Split the two execution traces to inspect each rule separately."
  Hint (strict := true) (hidden := true) "Enter `constructor`."
  constructor
  Hint (strict := true) "The legacy condition consumes the original 2, then the true branch pushes a new 2."
  Hint (strict := true) (hidden := true) "Evaluate the legacy trace with the kernel."
  Hint (strict := true) (hidden := true) "Enter `decide +kernel`."
  decide +kernel
  Hint (strict := true) "For Tapscript the check fails before either branch pushes its number."
  Hint (strict := true) (hidden := true) "Check the minimal-condition error with the same kernel tactic."
  Hint (strict := true) (hidden := true) "Enter `decide +kernel`."
  decide +kernel

Conclusion "A rule can specify both what a value means and how it must be represented. Signatures also have a required representation and a separate check of what they authorize."

NewDefinition Bitcoin.tapIf
