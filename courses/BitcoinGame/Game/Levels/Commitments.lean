import Game.Levels.Commitments.L01
import Game.Levels.Commitments.L02
import Game.Levels.Commitments.L03
import Game.Levels.Commitments.L04
import Game.Levels.Commitments.L05

World "Commitments"
Title "Inside a block"

Introduction "A serialized block begins with a fixed header and a CompactSize transaction count. The first transaction is a coinbase. The header commits to the ordered transaction IDs, while a separate coinbase output can commit to witness data."
