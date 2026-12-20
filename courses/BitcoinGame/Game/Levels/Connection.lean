import Game.Levels.Connection.L01
import Game.Levels.Connection.L02
import Game.Levels.Connection.L03
import Game.Levels.Connection.L04
import Game.Levels.Connection.L05

World "Connection"
Title "Connect a block"

Introduction "To **connect** a block, a node checks whether applying its transactions to the previous view gives an allowed new state. Order matters. One transaction may spend an ordinary output created earlier in the same block.

Our example processes only the ordinary one-input, one-output transactions. It updates a temporary view and adds the fees. If any transaction fails, the caller gets neither an updated view nor a fee total.

The coinbase appears first in the block, yet its maximum claim depends on the fees collected by the later transactions. We will compute that allowance and check separate limits on block resources."
