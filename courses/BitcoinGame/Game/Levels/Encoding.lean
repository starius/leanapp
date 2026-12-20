import Game.Levels.Encoding.L01
import Game.Levels.Encoding.L02
import Game.Levels.Encoding.L03
import Game.Levels.Encoding.L04
import Game.Levels.Encoding.L05

World "Encoding"
Title "Transaction bytes"

Introduction "The order is version, counted inputs, counted outputs and locktime. A transaction with witness data also carries a marker and flag after the version, then one witness stack per input before locktime."
