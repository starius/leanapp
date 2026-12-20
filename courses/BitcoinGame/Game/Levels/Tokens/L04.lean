import Game.Doc.Script

World "Tokens"
Level 4

Title "Negative zero"

Introduction "Script stores stack items as bytes. Their meaning depends on the operation. `scriptInt bs` reads a number, with the top bit of the last byte marking a negative sign. For one byte, that bit has weight 128 and the other seven bits give the magnitude. Thus `[129]` represents −1.

`truth bs` asks whether a condition counts as true. An empty item, all-zero bytes and **negative zero** count as false. Other byte strings count as true.

Find the magnitude of `[128]` after removing its sign bit. Verify both the numeric result and the Boolean result. This example is about interpretation, before any separate rule about minimal number encodings."

open Bitcoin

Statement : scriptInt [128] = 0 ∧ truth [128] = false := by
  Hint (strict := true) "What remains of the value 128 if the bit worth 128 is used only for the sign?"
  Hint (strict := true) (hidden := true) "Split the claim so you can inspect the numeric and Boolean interpretations separately."
  Hint (strict := true) (hidden := true) "Enter `constructor`."
  constructor
  Hint (strict := true) "The magnitude is zero. Its sign cannot make it a different integer."
  Hint (strict := true) (hidden := true) "Evaluate the number reader on this one byte."
  Hint (strict := true) (hidden := true) "Enter `rfl`."
  rfl
  Hint (strict := true) "The truth test recognizes this special encoding of zero."
  Hint (strict := true) (hidden := true) "Check that `truth` returns `false` on the sign byte alone."
  Hint (strict := true) (hidden := true) "Enter `rfl`."
  rfl

Conclusion "The parser has identified the instructions and their data. The next question is how those instructions change the stack."

NewDefinition Bitcoin.truth Bitcoin.scriptInt
