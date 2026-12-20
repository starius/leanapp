import Game.Metadata

open GT

World "PureNash"
Level 1
Title "Both defect"

Introduction "Prove that neither firm can gain by changing its action alone when both defect. Check each player separately."

/-- At `rowBest u r c`, every replacement row `a` earns at most what `r` earns against `c`. -/
DefinitionDoc GT.rowBest as "rowBest" insert "rowBest"

/-- At `colBest u r c`, every replacement column `b` earns at most what `c` earns against `r`. -/
DefinitionDoc GT.colBest as "colBest" insert "colBest"

/-- Both best-response inequalities hold at this profile. Only one player changes action at a time. -/
DefinitionDoc GT.pureNash as "pureNash" insert "pureNash"

Statement : pureNash dilemma true true := by
  Hint "Use `constructor`. For the row player try `intro a` and `cases a <;> decide`. Do the same for the column player."
  constructor
  · intro a
    cases a <;> decide
  · intro b
    cases b <;> decide

NewDefinition GT.rowBest GT.colBest GT.pureNash
