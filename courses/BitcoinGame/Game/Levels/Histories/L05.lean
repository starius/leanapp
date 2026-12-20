import Game.Doc.Chain

World "Histories"
Level 5

Title "Work cannot excuse invalidity"

Introduction "Now give the rival height 4 and work 500, but mark it invalid. The first candidate is still valid at height 2 with work 201.

Recall the conditional in `preferred a b`. Only a valid rival has to be matched in work. Prove that the first candidate still qualifies. This captures why adding more work cannot excuse a failed rule check."

open Bitcoin

Statement : preferred ⟨2,201,true⟩ ⟨4,500,false⟩ := by
  Hint (strict := true) "The rival is marked `false`. Which part of the preference rule depends on its validity?"
  Hint (strict := true) (hidden := true) "Open the definition of `preferred` to expose the condition on the rival."
  Hint (strict := true) (hidden := true) "Enter `unfold preferred`."
  unfold preferred
  Hint (strict := true) "The first candidate is valid. The implication about work has a false premise, so there is no work comparison left to meet."
  Hint (strict := true) (hidden := true) "Let `decide` check the concrete conjunction and implication."
  Hint (strict := true) (hidden := true) "Enter `decide`."
  decide
