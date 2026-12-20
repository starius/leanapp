import Game.Metadata

open GT

World "Repetition"
Level 4
Title "Is punishment credible?"

Introduction "Once a defection has occurred, the prescribed punishment is permanent mutual defection. Following it gives a constant one per round, worth one after normalization. If one firm cooperates for a single round instead, it gets zero today, and the punishment still continues tomorrow.

Prove that this deviation is strictly worse. The left side weights zero today by `1 - d` and the future payoff of one by `d`. The upper bound `hi : d < 1` means the present still matters."

Statement (d : ℚ) (lo : 0 ≤ d) (hi : d < 1) : (1-d)*0 + d*1 < 1 := by
  Hint "What does the payoff from the one-round switch reduce to?"
  Hint (hidden := true) "Its value is just `d`. Compare this with one using the strict upper bound `hi`."
  Hint (hidden := true) "Try `linarith`."
  linarith

Conclusion "We have checked one-period deviations while cooperating and while punishing. To rule out every possible change to an entire future strategy, one must also justify a one-shot deviation principle or give another proof."
