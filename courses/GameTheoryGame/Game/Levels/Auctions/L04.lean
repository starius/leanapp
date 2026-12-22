import Game.Metadata

open GT

World "Auctions"
Level 4
Title "Truthful bidding is weakly dominant"

Introduction "A bid is weakly dominant here if it earns at least as much as each alternative for every rival bid. Compare a deviation `b` on the left with the truthful bid `v` on the right. There are four possibilities.

| Does `b` win? | Does `v` win? | Comparison |
|---|---|---|
| Yes | Yes | Both pay `r` |
| Yes | No | The deviation buys at a loss |
| No | Yes | The deviation gives up a nonnegative surplus |
| No | No | Neither pays |

Prove all four in one argument. A tie counts as a win. The test `r ≤ b` determines the left outcome and `r ≤ v` independently determines the right outcome."

Statement (v b r : ℤ) : bidGain v b r ≤ bidGain v v r := by
  Hint (strict := true) "First decide whether the alternative bid wins."
  Hint (strict := true) (hidden := true) "Use a case split that retains either the winning inequality or its negation."
  Hint (strict := true) (hidden := true) "Try `by_cases hb : r ≤ b`."
  by_cases hb : r ≤ b
  Hint (strict := true) "The alternative wins. Does a truthful bid win as well?"
  Hint (strict := true) (hidden := true) "Split on whether the rival bid is affordable."
  Hint (strict := true) (hidden := true) "Try `by_cases hv : r ≤ v`."
  by_cases hv : r ≤ v
  Hint "Both bids win. What happens to the payment?"
  Hint (hidden := true) "Substitute both winning conditions. Each surplus becomes `v - r`."
  Hint (hidden := true) "Try `simp [bidGain, {hb}, {hv}]`."
  simp [bidGain, hb, hv]
  Hint "Only the deviation wins, so it pays more than the value."
  Hint (hidden := true) "Evaluate both auction outcomes using the win and the failed affordability test."
  Hint (hidden := true) "Try `simp [bidGain, {hb}, {hv}]`."
  simp [bidGain, hb, hv]
  Hint "The deviation’s surplus cannot exceed zero."
  Hint (hidden := true) "Use the negation of `r ≤ v` in integer arithmetic."
  Hint (hidden := true) "Try `omega`."
  omega
  Hint (strict := true) "The deviation loses. Could a truthful bid still win?"
  Hint (strict := true) (hidden := true) "Split once more on affordability."
  Hint (strict := true) (hidden := true) "Try `by_cases hv : r ≤ v`."
  by_cases hv : r ≤ v
  Hint "Truth-telling alone wins, at an affordable price."
  Hint (hidden := true) "The losing deviation earns zero while `r ≤ v` guarantees that the truthful surplus is nonnegative."
  Hint (hidden := true) "Try `simp [bidGain, {hb}, {hv}]`."
  simp [bidGain, hb, hv]
  Hint "Neither bid wins in the last case."
  Hint (hidden := true) "Simplify both gains to zero."
  Hint (hidden := true) "Try `simp [bidGain, {hb}, {hv}]`."
  simp [bidGain, hb, hv]

Conclusion "Bidding your value never loses surplus relative to any other bid, for every rival bid. This is why the second-price (Vickrey) auction is called truthful. There can still be many bids with the same payoff against one given rival, which is why the dominance is only weak."
