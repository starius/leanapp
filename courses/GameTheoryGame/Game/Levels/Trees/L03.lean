import Game.Metadata

open GT

World "Trees"
Level 3
Title "Start at the last decision"

Introduction "An entrant may stay out (`false`) or enter (`true`). After entry the incumbent can accommodate (`false`) or fight (`true`). The incumbent earns `2` by accommodating and `0` by fighting. Find its best response."

/-- Staying out pays `(1,3)`. Entry followed by accommodation pays `(2,2)` and entry followed by a fight pays `(0,0)`. -/
DefinitionDoc GT.entry as "entry" insert "entry"

Statement : ∃ fight, colBest entry true fight := by
  Hint "Supply the accommodating choice. Compare it with each possible alternative."
  refine ⟨false, ?_⟩
  intro b
  cases b <;> decide

NewDefinition GT.entry
