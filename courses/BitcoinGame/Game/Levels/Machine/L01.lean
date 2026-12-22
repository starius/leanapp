import Game.Doc.Script

World "Machine"
Level 1

Title "Push two numbers"

Introduction "The command bytes 81 through 96 push the small integers 1 through 16. To find the integer, subtract 80. For example, 81 puts the one-byte item `[1]` on the stack.

`execute code stack` runs an ordinary pre-SegWit, or **legacy**, script on the given starting stack. A normal return `.ok result` contains the final stack. An execution error has the form `.error reason`. The leading dot tells Lean to look up the constructor using the expected result type. `execute` applies the consensus rules for scripts that are in force today, including NULLDUMMY, which you will meet at the end of this world.

Trace `[82, 83]` starting from `[]`. Give the top byte `a` and the byte below it `b`. After you supply these two values, `by decide +kernel` lets Lean’s kernel evaluate this larger concrete check."

open Bitcoin

Statement : ∃ a b : UInt8, execute [82,83] [] = .ok [[a],[b]] := by
  Hint "After 82, the stack is `[[2]]`. The next push goes on the left."
  Hint (hidden := true) "The top item will contain 3. Give the two bytes in stack order and use `by decide +kernel` for the equality."
  Hint (hidden := true) "Enter `exact ⟨3, 2, by decide +kernel⟩`."
  exact ⟨3, 2, by decide +kernel⟩

NewDefinition Bitcoin.execute
