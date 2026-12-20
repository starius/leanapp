import Game.Doc.Chain

World "Histories"
Level 2

Title "A clock can catch up"

Introduction "A timestamp must exceed the previous median and be at most two hours ahead of the validating node. Show how advancing the local clock by one second can change the verdict."

open Bitcoin

Statement : timeOK 900 1000 8201 = false ∧ timeOK 900 1001 8201 = true := by
  Hint "The upper limit is the supplied clock plus 7,200 seconds."
  decide

NewDefinition Bitcoin.timeOK
