import Game.Doc.Chain

World "Headers"
Level 5

Title "A bounded adjustment"

Introduction "Every 2,016 mainnet blocks the interval from its first timestamp to its last is clamped to between one quarter and four times two weeks. Test both clamps before compact rounding."

open Bitcoin

Statement : retarget 400 1 = 100 ∧ retarget 400 9000000 = 1600 := by
  Hint "Scale the illustrative prior target by a quarter and by four."
  decide

NewDefinition Bitcoin.retarget
