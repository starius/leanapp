import Game.Levels.Encoding.L01
import Game.Levels.Encoding.L02
import Game.Levels.Encoding.L03
import Game.Levels.Encoding.L04
import Game.Levels.Encoding.L05

World "Encoding"
Title "Transaction bytes"

Introduction "Two nodes must agree on which bytes describe the same payment. **Serialization** puts the fields of a transaction into a specified order. Counts tell the reader how many entries come next.

The basic layout is `version → input count → inputs → output count → outputs → locktime`. Each input names an outpoint, carries a short program and has a sequence number. Each output holds an eight-byte amount and a spending program.

The newer witness layout can carry additional evidence for each input. You will compare both layouts and see which bytes determine the identifier used by the next payment. All list lengths in these exercises fit an unsigned 64-bit count."
