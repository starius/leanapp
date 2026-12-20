import Game.Doc.Script

World "Spending"
Level 4

Title "A native version-one output"

Introduction "**Taproot** is a newer set of spending rules described in BIP341. Once active, it applies to a native version-1 witness program with a 32-byte payload. The payload encodes an output public key.

Compare two calls to `route` with the same version and length. The second Boolean changes from direct (`false`) to P2SH-wrapped (`true`). The first case selects `.taproot`. In this model, `.future` means the current dispatch has no assigned checks for that witness form. It does not report successful authorization.

Prove the two dispatch results. This distinction matters even if the inner bytes look the same."

open Bitcoin

Statement : route true false 1 32 = .taproot ∧ route true true 1 32 = .future := by
  Hint "The four arguments give activation, nesting, version and byte count. Only nesting changes."
  Hint (hidden := true) "Both comparisons have concrete arguments. You can use `decide` on the entire conjunction."
  Hint (hidden := true) "Enter `decide`."
  decide
