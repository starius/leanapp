import Game.Doc.Blocks

World "Clocks"
Level 2

Title "The parent clock"

Introduction "A block’s **parent** is the previous block. Under BIP113, a timestamp lock is compared with the parent’s **median time past** (MTP) instead of the new block’s own timestamp. A miner can choose its block’s timestamp fairly freely, but cannot easily move a median of eleven earlier blocks. Collect the last eleven timestamps, or all available if fewer, ending with the parent. Sort them and take the middle entry, using the upper middle for an even length.

For instance, the median of `[11, 7, 9]` is 9. The caller has already computed the median in our exercise.

Both calls to `finalAt` use height 700,000 and time 600,000,000. The lock is exactly that time. Compare a sequence of 1 with the all-final list `[0xffffffff]`. Only one allows the transaction through this check."

open Bitcoin

Statement : finalAt 700000 600000000 600000000 [1] = false ∧ finalAt 700000 600000000 600000000 [0xffffffff] = true := by
  Hint "This threshold is a timestamp. Changing the sequence does not move that timestamp."
  Hint (hidden := true) "The first call requires strict inequality. The second can use the all-final override. Check both concrete outcomes together."
  Hint (hidden := true) "Enter `decide`."
  decide
