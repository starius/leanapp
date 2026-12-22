import Game.Levels.Signatures.L01
import Game.Levels.Signatures.L02
import Game.Levels.Signatures.L03
import Game.Levels.Signatures.L04

World "Signatures"
Title "What a signature covers"

Introduction "A **signature** is evidence for a particular message under a public key. A node reconstructs the message from the spend and checks the signature against it. The message format matters. A signature protects only the fields that are part of its message. A field left out could be changed without making the signature invalid.

We separate three jobs. Read the signature’s format. Check that the supplied public key is the intended one. Assemble exactly the bytes the verifier needs.

The examples take digests and the cryptographic checker as inputs. You will prove which checks a successful result entails and which fields occupy particular byte positions. You do not need keys or a live transaction."
