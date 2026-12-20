import Game.Metadata

open GT

World "Potential"
Level 1
Title "An exact potential"

Introduction "The total of successive user costs is `1 + 2` on a shared road and `1 + 1` on separate roads. Prove that a unilateral switch changes this potential by exactly the change in individual cost. The equality is rearranged to avoid subtraction of natural numbers."

/-- Each driver pays `2` on a shared road and `1` on an empty road after joining it. -/
DefinitionDoc GT.cost as "cost" insert "cost"

/-- For each road add the costs of its first, second and subsequent users up to its current load. The total is `3` if both drivers share and `2` if they split. -/
DefinitionDoc GT.congestion as "congestion" insert "congestion"

Statement (a b alternative : Bool) : congestion alternative b + cost a b = congestion a b + cost alternative b := by
  Hint "Compare the old and new choices with the other driver’s fixed road. Split on all three actions."
  cases a <;> cases b <;> cases alternative <;> decide

NewDefinition GT.cost GT.congestion
