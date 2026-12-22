import Game.Doc.Chain

World "History"
Level 2

Title "An ancestry condition"

Introduction "BIP34 made the block height part of the coinbase input script. Once the input script of every coinbase must start by pushing its own height, two such coinbases at different heights cannot be identical. On a chain known to contain the designated BIP34 activation block, Bitcoin Core v28.0 can use that history to skip many explicit BIP30 checks. The last argument to `enforce30` records this **ancestry** condition.

This shortcut has a cutoff. Older scripts could already have begun with bytes that encode some later height. Core restores the explicit check from height 1,983,702.

Use `true` for the known ancestor and 0 for an ordinary nonexceptional hash. Compare the last height before the cutoff with the cutoff itself."

open Bitcoin

Statement : enforce30 1983701 0 true = false ∧ enforce30 1983702 0 true = true := by
  Hint "The known ancestor is present in both examples. Only the height changes."
  Hint (hidden := true) "The shortcut requires a height strictly below the cutoff. Decide both tests together."
  Hint (hidden := true) "Enter `decide`."
  decide
