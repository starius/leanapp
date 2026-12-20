import Game.Metadata

open GT

World "PureNash"
Level 1
Title "Both defect"

Introduction "Both firms defect in `dilemma true true` and earn `(1, 1)`. To test whether that outcome is stable, let one firm at a time consider a different action while the other keeps defecting.

The claim `pureNash u r c` joins two tests. In `rowBest u r c`, every replacement row `a` must satisfy `(u a c).1 ≤ (u r c).1`. In `colBest u r c`, every replacement column `b` must satisfy `(u r b).2 ≤ (u r c).2`. Trying the current action again is allowed, so equality matters."

/-- At `rowBest u r c`, every replacement row `a` earns at most what `r` earns against `c`. -/
DefinitionDoc GT.rowBest as "rowBest" insert "rowBest"

/-- At `colBest u r c`, every replacement column `b` earns at most what `c` earns against `r`. -/
DefinitionDoc GT.colBest as "colBest" insert "colBest"

/-- Both best-response inequalities hold at this profile. Only one player changes action at a time. -/
DefinitionDoc GT.pureNash as "pureNash" insert "pureNash"

Statement : pureNash dilemma true true := by
  Hint "Each firm has its own incentive test. Which firm’s payoff comes first?"
  Hint (hidden := true) "The definition of `pureNash` is a conjunction. Split it directly."
  Hint (hidden := true) "Try `constructor`."
  constructor
  Hint "Hold the column at defection. Test any replacement for the row."
  Hint (hidden := true) "The definition of `rowBest` begins with “for every replacement.” Use `intro`."
  Hint (hidden := true) "Try `intro a`."
  intro a
  Hint "The row firm can switch to cooperation or keep defecting."
  Hint (hidden := true) "Split on the proposed row action `{a}`."
  Hint (hidden := true) "Try `cases {a}`."
  cases a
  Hint "A lone cooperator gets zero."
  Hint (hidden := true) "Compare the deviation payoff `0` with the current payoff `1`."
  Hint (hidden := true) "Try `decide`."
  decide
  Hint "Keeping the current row action gives no change."
  Hint (hidden := true) "Check the tie `1 ≤ 1`."
  Hint (hidden := true) "Try `decide`."
  decide
  Hint "Now hold the row at defection and test the column firm’s alternatives."
  Hint (hidden := true) "Introduce the replacement column."
  Hint (hidden := true) "Try `intro b`."
  intro b
  Hint "The column firm also has two possible actions."
  Hint (hidden := true) "Split on `{b}`."
  Hint (hidden := true) "Try `cases {b}`."
  cases b
  Hint "If the column firm cooperates alone, read the second entry of `(5, 0)`."
  Hint (hidden := true) "This leaves `0 ≤ 1`."
  Hint (hidden := true) "Try `decide`."
  decide
  Hint "Staying with defection leaves the column firm’s payoff unchanged."
  Hint (hidden := true) "This last tie is allowed."
  Hint (hidden := true) "Try `decide`."
  decide

NewDefinition GT.rowBest GT.colBest GT.pureNash
