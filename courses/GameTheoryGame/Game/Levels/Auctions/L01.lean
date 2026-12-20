import Game.Metadata

open GT

World "Auctions"
Level 1
Title "Your bid is not the price"

Introduction "Read `bidGain v b r` from left to right. The item is worth `v` to you, you bid `b`, and the highest rival bid is `r`. You win if `r ≤ b`, including a tie. Your surplus, or gain from the transaction, is `v - r` if you win and zero otherwise.

Here the value is nine and the highest rival bid is six. Compare matching that bid with bidding twelve. Show that both bids give the same gain and that the gain is positive. This explains why bidding above your value need not hurt against this particular rival bid."

/-- Your value is `v`, your bid is `b` and the highest rival bid is `r`. The surplus `bidGain v b r` is `v - r` if `r ≤ b` and zero otherwise. This bidder wins ties. -/
DefinitionDoc GT.bidGain as "bidGain" insert "bidGain"

Statement : bidGain 9 6 6 = bidGain 9 12 6 ∧ 0 < bidGain 9 6 6 := by
  Hint "Which number changes between the two transactions? Which number sets the price?"
  Hint (hidden := true) "Separate equality of gains from positivity."
  Hint (hidden := true) "Try `constructor`."
  constructor
  Hint "The bid of six ties and the bid of twelve wins outright."
  Hint (hidden := true) "Both wins yield the same surplus `9 - 6`."
  Hint (hidden := true) "Try `decide`."
  decide
  Hint "Does winning at the tie price leave anything after paying the seller?"
  Hint (hidden := true) "Compare zero with `9 - 6`."
  Hint (hidden := true) "Try `decide`."
  decide

NewDefinition GT.bidGain
