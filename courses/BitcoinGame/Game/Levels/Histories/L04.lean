import Game.Doc.Chain

World "Histories"
Level 4

Title "Shorter can win"

Introduction "A `Candidate` record is written `⟨height, work, valid⟩`. The first field gives the tip height, the second the accumulated work and the last a supplied Boolean verdict. The examples compare branches from the same starting point.

`preferred a b` says that `a` is valid and, **if** `b` is valid, `b.work ≤ a.work`. The symbol `→` in a goal means *if … then …*. This definition deliberately leaves height out of the comparison.

Compare a valid candidate at height 2 with work 201 against one at height 3 with work 200. Prove that the shorter candidate qualifies."

open Bitcoin

Statement : preferred ⟨2,201,true⟩ ⟨3,200,true⟩ := by
  Hint (strict := true) "First check eligibility, then compare the totals. Counting blocks alone gives the wrong order here."
  Hint (strict := true) (hidden := true) "Use `unfold` to display the two conditions hidden in `preferred`."
  Hint (strict := true) (hidden := true) "Enter `unfold preferred`."
  unfold preferred
  Hint (strict := true) "Both candidates are valid. The only work inequality required is `200 ≤ 201`."
  Hint (strict := true) (hidden := true) "Now that both conditions are visible and all fields are concrete, use the decision procedure."
  Hint (strict := true) (hidden := true) "Enter `decide`."
  decide

NewDefinition Bitcoin.preferred Bitcoin.Candidate
