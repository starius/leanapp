import Game.Levels.Spending.L01
import Game.Levels.Spending.L02
import Game.Levels.Spending.L03
import Game.Levels.Spending.L04
import Game.Levels.Spending.L05
import Game.Levels.Spending.L06

World "Spending"
Title "How an input spends a coin"

Introduction "Who sets the condition for a payment? The earlier output carries a **locking script**. To spend it, an input supplies an **unlocking script**, witness data, or both. The node retrieves the old output before deciding which rules to run.

We start with a pair of legacy scripts. Later outputs can name a script by its hash, or mark a versioned witness program for special handling. A **native** witness program appears directly in the output. A **nested** one sits inside another script format.

Keep three questions separate. Which kind of output is this? What evidence does it require? Did that evidence pass? Several exercises answer only the first question."
