import Game.Metadata

open GT

World "Potential"
Level 1
Title "An exact potential"

Introduction "A road costs each driver the number of drivers using it. In `cost a b` your road is `a` and the other driver’s is `b`. The Boolean labels simply distinguish the roads.

To compute the potential `congestion a b`, count one for the first user on each road and two for a second user. This differs from adding the drivers’ current costs.

| Roads | Your cost | Total current cost | Potential |
|---|---|---|---|
| Same | `2` | `2 + 2 = 4` | `1 + 2 = 3` |
| Different | `1` | `1 + 1 = 2` | `1 + 1 = 2` |

Let only you change from `a` to `alternative`. Prove that new potential minus old potential equals new cost minus old cost. Subtraction of natural numbers stops at zero (in ℕ, `1 - 2 = 0`), so the goal avoids it. It states the same identity with additions only: new potential + old cost = old potential + new cost."

/-- If you choose `a` and the other driver chooses `b`, `cost a b` is two on a shared road and one on a road you use alone. Lower cost is better. -/
DefinitionDoc GT.cost as "cost" insert "cost"

/-- The potential `congestion a b` counts successive user costs on each road. Sharing gives `1 + 2 = 3`, while splitting gives `1 + 1 = 2`. It tracks individual cost changes. -/
DefinitionDoc GT.congestion as "congestion" insert "congestion"

Statement (a b alternative : Bool) : congestion alternative b + cost a b = congestion a b + cost alternative b := by
  Hint "What stays fixed during a unilateral change? The other driver always uses `b`."
  Hint (hidden := true) "First separate the two possible starting roads for you."
  Hint (hidden := true) "Try `cases a`."
  cases a
  Hint "Starting on the first road, compare staying there with switching, for either location of the other driver."
  Hint (hidden := true) "Consider both values of `b` and both new choices. Compute the two sums in each case."
  Hint (hidden := true) "Try `cases b <;> cases alternative <;> decide`."
  cases b <;> cases alternative <;> decide
  Hint "The second starting road has exactly the same cost schedule."
  Hint (hidden := true) "Check the four possibilities for the other driver and your new road again."
  Hint (hidden := true) "Try `cases b <;> cases alternative <;> decide`."
  cases b <;> cases alternative <;> decide

NewDefinition GT.cost GT.congestion
