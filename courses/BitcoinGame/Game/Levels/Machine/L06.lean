import Game.Doc.Script

World "Machine"
Level 6

Title "An extra argument"

Introduction "A **Bitcoin Improvement Proposal** (BIP) documents a change or convention. A multisignature script can require several signatures from a set of public keys. The legacy opcode `OP_CHECKMULTISIG` (174) also consumes one extra stack item, called the **dummy**, because of a historical bug. BIP147 introduced the **NULLDUMMY** rule, which requires that extra item to be empty.

`OP_CHECKMULTISIG` reads, from the top: the number of public keys, then that many keys, then the number of required signatures, then that many signatures, and finally the dummy. (A public key and a signature are byte strings used to prove permission to spend. The world on what a signature covers explains them.) The artificial stack `[[], [], [1]]` therefore asks for zero keys and zero signatures, using empty items for both counts. It leaves `[1]` in the dummy position. No signatures need to be checked here.

`execute` applies the consensus rules in force today, so NULLDUMMY is active. Verify the specific error `.sigNullDummy`. The example isolates the extra item from any question of cryptographic validity."

open Bitcoin

Statement : execute [174] [[],[],[1]] = .error .sigNullDummy := by
  Hint "Remove the two zero counts. What byte string occupies the dummy position?"
  Hint (hidden := true) "The item `[1]` contains a byte. Check the predicted NULLDUMMY error using the same tactic as for underflow."
  Hint (hidden := true) "Enter `decide +kernel`."
  decide +kernel

Conclusion "You can now trace a small program. A node checking an input also has to decide which programs and which success conditions apply."
