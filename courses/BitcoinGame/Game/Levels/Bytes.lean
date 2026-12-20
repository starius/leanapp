import Game.Levels.Bytes.L01
import Game.Levels.Bytes.L02
import Game.Levels.Bytes.L03
import Game.Levels.Bytes.L04
import Game.Levels.Bytes.L05

World "Bytes"
Title "Bytes"

Introduction "Two nodes receive the same bytes. One reads the pair `[1, 2]` as 258, the other as 513. Which is right? They need a rule for which position carries more weight.

Bitcoin messages are split into **fields**, each with a job such as storing an amount. A fixed-width field always takes the same number of bytes. We will write numbers into fields, read them back and prove that the next field survives.

In Lean, `[1, 2]` is an ordered list. Read its entries from left to right in the order sent. `[]` is the empty list. The word **Bytes** in a goal means a list of bytes."
