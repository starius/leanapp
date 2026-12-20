import Game.Metadata

open GT

World "Auctions"
Level 3
Title "The cost of overbidding"

Introduction "Suppose instead that the rival bid exceeds your value (`dear : v < r`). A truthful bid loses. If you bid high enough to win (`win : r ≤ b`), the auction charges you more than the item is worth to you.

Show a strict loss from that change. The comparison keeps both the value and the rival bid fixed. Only your bid differs."

Statement (v b r : ℤ) (dear : v < r) (win : r ≤ b) : bidGain v b r < bidGain v v r := by
  Hint (strict := true) "Can the bid `v` meet the winning threshold `r`?"
  Hint (strict := true) (hidden := true) "Convert `v < r` into the negation of `r ≤ v`."
  Hint (strict := true) (hidden := true) "Try `have miss := not_le_of_gt dear`."
  have miss := not_le_of_gt dear
  Hint "Truth-telling now earns zero while the higher bid buys the item."
  Hint (hidden := true) "Expose the two winning tests before changing them."
  Hint (hidden := true) "Try `unfold bidGain`."
  unfold bidGain
  Hint "The winning surplus is negative at this price."
  Hint (hidden := true) "Evaluate the two tests, leaving the strict comparison between value and price."
  Hint (hidden := true) "Try `simp [win, {miss}]`."
  simp [win, miss]
  Hint "Paying the higher price hurts the bidder."
  Hint (hidden := true) "The assumption `dear` says that `v` is strictly smaller than `r`."
  Hint (hidden := true) "Try `omega`."
  omega
