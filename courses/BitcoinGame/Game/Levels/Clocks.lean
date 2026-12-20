import Game.Levels.Clocks.L01
import Game.Levels.Clocks.L02
import Game.Levels.Clocks.L03
import Game.Levels.Clocks.L04
import Game.Levels.Clocks.L05

World "Clocks"
Title "When can a coin be spent?"

Introduction "A valid signature need not make an output spendable **yet**. A time lock delays when a transaction may enter a block. Bitcoin can count blocks using height, or use timestamps measured in seconds.

An **absolute** lock sets a threshold for the whole transaction. A **relative** lock measures the age of a particular input’s coin. A script can require the spender to set one of these locks. The node still checks the actual height or time of the block under consideration.

For example, a requirement tied to height 200 stays fixed. A three-block wait moves with the height at which the coin was created. Pay attention to whether equality at a boundary is enough."
