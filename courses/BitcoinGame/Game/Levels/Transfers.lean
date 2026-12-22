import Game.Levels.Transfers.L01
import Game.Levels.Transfers.L02
import Game.Levels.Transfers.L03
import Game.Levels.Transfers.L04
import Game.Levels.Transfers.L05

World "Transfers"
Title "Transactions"

Introduction "One bitcoin is 100 million **satoshis**, usually shortened to sats. Imagine a digital banknote worth 5,000 sats. To pay someone 4,700, a transaction hands in that note and creates a new one worth 4,700. The remaining 300 go as a fee to the **miner**, the participant who includes the transaction in a block.

Bitcoin calls such a note an **output**. Each output pairs an amount with a condition for spending it. An **input** names an earlier output and supplies data intended to satisfy that condition. A **transaction** groups the inputs and the new outputs.

Our example uses just one of each. We will first check facts visible inside the transaction. Later we will ask whether the old output still exists and whether the supplied data actually unlocks it."
