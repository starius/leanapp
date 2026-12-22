import Game.Doc.Chain

World "History"
Level 1

Title "An exception has an identity"

Introduction "An output is indexed by a transaction ID and an output number. If a later transaction reused that ID, it could overwrite an earlier unspent entry. Duplicate IDs actually happened. Before BIP34, which you will meet next, a coinbase did not have to contain the block height. In 2010 two blocks contained coinbase transactions identical to earlier ones, byte for byte, so they had the same txids. BIP30 guards against overwrites. Those two old mainnet blocks are its specific exceptions.

`enforce30 height id hasBip34Ancestor` returns `true` when a node should **perform an explicit overwrite check**. A false result means to skip that check. Neither result alone accepts the block. Keep the last argument false for these early heights. We will study it next.

`repeatA` is the recorded block hash at height 91,842. `repeatB` belongs to the other exception at 91,880. Try each hash at height 91,842 and show why height alone is insufficient."

open Bitcoin

Statement : enforce30 91842 repeatA false = false ∧ enforce30 91842 repeatB false = true := by
  Hint (strict := true) "The exception is a pair of values. Match both the proposed height and the block hash."
  Hint (strict := true) (hidden := true) "Separate the two identities so you can see when the explicit check is selected."
  Hint (strict := true) (hidden := true) "Enter `constructor`."
  constructor
  Hint (strict := true) "The first call supplies the matching height and hash of the first exception."
  Hint (strict := true) (hidden := true) "For that one specific block the explicit test is skipped. Evaluate the Boolean."
  Hint (strict := true) (hidden := true) "Enter `decide`."
  decide
  Hint (strict := true) "The second hash is historically exceptional only at its own height. It does not pair with 91,842."
  Hint (strict := true) (hidden := true) "Check that the explicit overwrite test stays enabled here."
  Hint (strict := true) (hidden := true) "Enter `decide`."
  decide

NewDefinition Bitcoin.enforce30 Bitcoin.repeatA Bitcoin.repeatB
