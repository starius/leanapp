import Game.Doc.Script

World "Machine"
Level 2

Title "Addition"

Introduction "The opcode 147, written `OP_ADD`, removes two items, reads each as a Script number, and pushes their sum. Deeper items stay where they were. For example, adding on `[[4], [1], [8]]` leaves `[[5], [8]]`.

In the goal the code is `[147]` and the starting stack is `[[3], [2], [9]]`. Supply the byte `n` for the result of the addition. The lower item 9 lets you check whether the operation consumed exactly two items."

open Bitcoin

Statement : ∃ n : UInt8, execute [147] [[3],[2],[9]] = .ok [[n],[9]] := by
  Hint "Which two numbers can the instruction reach from the top before it pushes anything?"
  Hint (hidden := true) "Add 3 and 2. Supply their sum for `n`, leave `[9]` below it and check the equality with `by decide +kernel`."
  Hint (hidden := true) "Enter `exact ⟨5, by decide +kernel⟩`."
  exact ⟨5, by decide +kernel⟩
