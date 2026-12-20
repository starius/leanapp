import Game.Doc.Script

World "Machine"
Level 4

Title "Choose a branch"

Introduction "A conditional chooses which instructions to execute. In the program `[99, 82, 103, 83, 104]` the five bytes mean the following.

| Byte | Action |
|---|---|
| 99 | `IF` pops and tests the top item |
| 82 | Push 2 in the true branch |
| 103 | `ELSE` switches branches |
| 83 | Push 3 in the false branch |
| 104 | `ENDIF` closes the conditional |

The starting stack `[[]]` has exactly one item. Decide which branch runs and supply the byte it leaves behind. Remember that the conditional consumes its input."

open Bitcoin

Statement : ∃ n : UInt8, execute [99,82,103,83,104] [[]] = .ok [[n]] := by
  Hint "The item being tested is the empty byte string. What value did the truth test assign it?"
  Hint (hidden := true) "The false branch pushes 3. The old item is gone, so there is just one witness byte to give."
  Hint (hidden := true) "Enter `exact ⟨3, by decide +kernel⟩`."
  exact ⟨3, by decide +kernel⟩
