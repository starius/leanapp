import Game.Levels.Histories.L01
import Game.Levels.Histories.L02
import Game.Levels.Histories.L03
import Game.Levels.Histories.L04
import Game.Levels.Histories.L05
import Game.Levels.Histories.L06

World "Histories"
Title "Competing histories"

Introduction "Two valid blocks can name the same parent. Nodes may learn about their descendants in different orders, producing competing branches with a shared past. A node switches to a competing branch when that branch is valid and has more total work.

To compare branches, add the work credited to their headers. We will supply the resulting totals and a verdict about the validity of each history. A chain must pass the relevant checks before its work can make it preferable.

Our comparison allows a tie. It does not model which tied branch a particular node keeps or how it restores an earlier coin view when changing branches."
