import Game.Doc.Chain

World "Headers"
Level 5

Title "A bounded adjustment"

Introduction "Every 2,016 mainnet blocks, the target is adjusted using the time between the first and last timestamps of that interval. The reference duration is two weeks, or 1,209,600 seconds.

The model `retarget previous elapsed` first limits the elapsed time to between one quarter and four times that duration. It multiplies the previous target by the limited time, divides by the reference duration using whole numbers, then applies the mainnet cap. Rounding into the compact field is a separate step.

Start from a small illustrative target of 400. Check which limits apply to elapsed times of 1 second and 9,000,000 seconds. Neither result is near the mainnet cap."

open Bitcoin

Statement : retarget 400 1 = 100 ∧ retarget 400 9000000 = 1600 := by
  Hint "The first time is below the minimum. The second is above the maximum."
  Hint (hidden := true) "The effective scale factors are one quarter and four. Check both resulting targets with the decision procedure."
  Hint (hidden := true) "Enter `decide`."
  decide

Conclusion "Checking the target for one block is only part of comparing chains. Next we will distinguish the number of blocks from the work credited to their headers."

NewDefinition Bitcoin.retarget
