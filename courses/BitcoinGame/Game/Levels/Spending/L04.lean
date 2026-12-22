import Game.Doc.Script

World "Spending"
Level 4

Title "A native version-one output"

Introduction "**Taproot** is a newer set of spending rules described in BIP341. Once active, it applies to a native version-1 witness program with a 32-byte payload. The payload encodes an output public key.

Compare two calls to `route` with the same version and length. The second Boolean changes from direct (`false`) to P2SH-wrapped (`true`). The first case selects `.taproot`.

In the wrapped case here, `.future` means there are no further witness checks. The spender must still reveal the matching redeem script in a single push. Running that script leaves its 32-byte payload on top of the stack, and the payload must count as true in Script. Anyone who knows such a script can spend the output without a signature. Bitcoin Core v28.0’s default **relay policy** refuses to forward this spend. A future tightening of the consensus rules, called a **soft fork**, could give this form a new meaning. The route tells us which checks come next. It does not establish that the whole spend succeeds.

Prove the two dispatch results. The same 32 bytes get Taproot rules only when they appear directly in the output."

open Bitcoin

Statement : route true false 1 32 = .taproot ∧ route true true 1 32 = .future := by
  Hint "The four arguments give activation, nesting, version and byte count. Only nesting changes."
  Hint (hidden := true) "Both comparisons have concrete arguments. You can use `decide` on the entire conjunction."
  Hint (hidden := true) "Enter `decide`."
  decide
