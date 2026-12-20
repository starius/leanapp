import Game.Doc.Chain

World "Evidence"
Level 3

Title "Read the specification"

Introduction "For an arbitrary `b : Budget`, the proposition `Within b` lists the same four requirements as inequalities. In order they bound weight, signature-operation cost, total fees and the coinbase claim.

A proof `ok` of four conditions joined by `∧` is grouped to the right. Its first part `ok.1` proves the weight bound. The rest `ok.2` contains three conditions. Following `.2` twice more reaches the fourth, `b.claim ≤ subsidy b.height + b.fees`.

Use that information to bound the newly claimed value after subtracting the fees. This time the block’s measurements are unknown."

open Bitcoin

Statement (b : Budget) (ok : Within b) : b.claim - b.fees ≤ subsidy b.height := by
  Hint (strict := true) "You need the last condition. The other three bounds do not mention the claim."
  Hint (strict := true) (hidden := true) "Follow the right projection three times on `{ok}`. Use `have` to name the resulting inequality."
  Hint (strict := true) (hidden := true) "Enter `have cap := {ok}.2.2.2`."
  have cap := ok.2.2.2
  Hint (strict := true) "The claim is bounded by subsidy plus fees. Subtracting fees leaves at most the subsidy, even when subtraction stops at zero."
  Hint (strict := true) (hidden := true) "Apply the same linear arithmetic reasoning as in the block connection exercise."
  Hint (strict := true) (hidden := true) "Enter `omega`."
  omega

NewDefinition Bitcoin.Within
