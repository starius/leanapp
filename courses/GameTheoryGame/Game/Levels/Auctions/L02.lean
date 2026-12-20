import Game.Metadata

open GT

World "Auctions"
Level 2
Title "When the rival bid is affordable"

Introduction "A truthful bid reports your value, so its gain is `bidGain v v r`. A deviation bids some other amount `b`. Suppose the price is affordable (`r ≤ v`) but the deviation loses (`b < r`).

Prove that losing cannot improve on truthful bidding. Equality is possible if the item costs exactly what it is worth. The challenge in Lean is to turn each comparison into the correct branch of the auction rule."

Statement (v b r : ℤ) (affordable : r ≤ v) (lose : b < r) : bidGain v b r ≤ bidGain v v r := by
  Hint (strict := true) "Winning is tested as `r ≤ b`. How does the assumption `b < r` settle this test?"
  Hint (strict := true) (hidden := true) "The rule `not_le_of_gt` turns the strict inequality into `¬ r ≤ b`."
  Hint (strict := true) (hidden := true) "Try `have miss := not_le_of_gt lose`."
  have miss := not_le_of_gt lose
  Hint "The deviation loses and truth-telling wins. What gains remain?"
  Hint (hidden := true) "Expose the two tests of whether the bid meets the threshold."
  Hint (hidden := true) "Try `unfold bidGain`."
  unfold bidGain
  Hint "Losing gives zero. Can an affordable purchase give less than that?"
  Hint (hidden := true) "Substitute the failed test `{miss}` and the successful test `affordable`. The surplus is nonnegative by `r ≤ v`."
  Hint (hidden := true) "Try `simp [affordable, {miss}]`."
  simp [affordable, miss]

NewTheorem not_le_of_gt
