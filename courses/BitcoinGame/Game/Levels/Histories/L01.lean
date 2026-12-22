import Game.Doc.Chain

World "Histories"
Level 1

Title "The initial view"

Introduction "All mainnet histories start with the same **genesis block**, at height zero. It has a special rule: Bitcoin Core never adds the genesis block’s coinbase output to the set of spendable outputs, so its 50 bitcoins can never be spent.

`genesisCoins` represents the initial view immediately after genesis. Applying a view to an outpoint looks for its coin. For example, `genesisCoins ⟨42, 0⟩` asks about the first output of transaction 42.

Prove the lookup returns `none` for an arbitrary outpoint `p`, including any reference to the genesis coinbase."

open Bitcoin

Statement (p : Outpoint) : genesisCoins p = none := by
  Hint "An empty view returns the same answer for every key. You never need to inspect the outpoint."
  Hint (hidden := true) "Reduce the definition of the initial view. Both sides are the same optional value."
  Hint (hidden := true) "Enter `rfl`."
  rfl

NewDefinition Bitcoin.genesisCoins
