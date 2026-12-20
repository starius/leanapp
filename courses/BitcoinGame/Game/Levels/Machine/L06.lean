import Game.Doc.Script

World "Machine"
Level 6

Title "An extra argument"

Introduction "A multisignature script can ask for several signatures from a set of public keys. The legacy opcode `OP_CHECKMULTISIG` (174) also consumes one extra stack item, a historical quirk. A **Bitcoin Improvement Proposal** (BIP) documents a change or convention. BIP147 introduced the **NULLDUMMY** rule requiring that extra item to be empty.

The artificial stack `[[], [], [1]]` requests zero public keys and zero signatures, using empty items for both counts. It leaves `[1]` in the extra position. No signatures need to be checked here.

With this rule active, verify the specific error `.sigNullDummy`. The example isolates the extra item from any question of cryptographic validity."

open Bitcoin

Statement : execute [174] [[],[],[1]] = .error .sigNullDummy := by
  Hint "Remove the two zero counts. What byte string occupies the dummy position?"
  Hint (hidden := true) "The item `[1]` contains a byte. Check the predicted NULLDUMMY error using the same tactic as for underflow."
  Hint (hidden := true) "Enter `decide +kernel`."
  decide +kernel

Conclusion "You can now trace a small program. A node checking an input also has to decide which programs and which success conditions apply."
