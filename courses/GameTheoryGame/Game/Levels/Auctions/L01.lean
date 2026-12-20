import Game.Metadata

open GT

World "Auctions"
Level 1
Title "Your bid is not the price"

Introduction "An item is worth `9` to you and the highest rival bid is `6`. Compare bidding exactly `6` with bidding `12`. Verify both give the same positive surplus."

/-- If the highest rival bid is at most your bid, win and receive `v - rival`. Otherwise receive zero. -/
DefinitionDoc GT.bidGain as "bidGain" insert "bidGain"

Statement : bidGain 9 6 6 = bidGain 9 12 6 ∧ 0 < bidGain 9 6 6 := by
  Hint "A tie is a win for this bidder. Both winning bids pay the rival’s price."
  constructor <;> decide

NewDefinition GT.bidGain
