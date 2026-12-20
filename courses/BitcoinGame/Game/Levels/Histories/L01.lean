import Game.Doc.Chain

World "Histories"
Level 1

Title "The initial view"

Introduction "The genesis block anchors the chain. Its coinbase never enters the ordinary spendable set. Establish the lookup result for any outpoint."

open Bitcoin

Statement (p : Outpoint) : genesisCoins p = none := by
  Hint "The initial view has no entries."
  rfl
