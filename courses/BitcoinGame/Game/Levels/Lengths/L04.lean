import Game.Doc.Wire

World "Lengths"
Level 4

Title "Prefix or complete message?"

Introduction "Consider a count followed by the first byte of another field. `readCount` is meant for this situation. It returns the unused suffix. The stricter reader `wholeCount` insists that the count occupy the entire message. For example, `wholeCount [7] = some 7` but `wholeCount [7, 8] = none`.

For `[2, 99]`, prove that the first reader succeeds and the second fails. In Lean, `P ∧ Q` means that **both** statements must hold. The tactic `constructor` gives you the two goals in order."

open Bitcoin

Statement : readCount [2, 99] = some (2, [99]) ∧ wholeCount [2, 99] = none := by
  Hint (strict := true) "Ask two questions. Can the first byte be read as a count? Is anything left over?"
  Hint (strict := true) (hidden := true) "Split the conjunction so that each reader gets its own goal."
  Hint (strict := true) (hidden := true) "Enter `constructor`."
  constructor
  Hint (strict := true) "The first goal allows later fields. Read one byte and leave 99 alone."
  Hint (strict := true) (hidden := true) "Check the pair inside `some` by computing the prefix read."
  Hint (strict := true) (hidden := true) "Enter `rfl`."
  rfl
  Hint (strict := true) "The second goal requires an empty suffix. There is still a byte left."
  Hint (strict := true) (hidden := true) "The complete reader therefore returns `none`. Check by computation."
  Hint (strict := true) (hidden := true) "Enter `rfl`."
  rfl

Conclusion "A successful prefix read gives the next parser a place to start. The caller decides when the entire message must have been consumed."

NewTactic constructor

NewDefinition Bitcoin.wholeCount
