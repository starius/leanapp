import Game.Levels.Machine.L01
import Game.Levels.Machine.L02
import Game.Levels.Machine.L03
import Game.Levels.Machine.L04
import Game.Levels.Machine.L05
import Game.Levels.Machine.L06

World "Machine"
Title "Executing Script"

Introduction "Read a stack with its top on the **left**. When a program pushes a new item, the old items move one place to the right. When an operation pops an item, it removes the leftmost one. Each item is a byte string.

| Stack | Meaning |
|---|---|
| `[]` | No items |
| `[[]]` | One empty item |
| `[[3], [2]]` | 3 on top of 2 |

We will run one small program at a time. Predict the stack after each instruction before asking Lean to check the trace. Finishing without an execution error and leaving a true value are two different questions."
