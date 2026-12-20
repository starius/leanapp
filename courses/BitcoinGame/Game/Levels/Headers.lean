import Game.Levels.Headers.L01
import Game.Levels.Headers.L02
import Game.Levels.Headers.L03
import Game.Levels.Headers.L04
import Game.Levels.Headers.L05

World "Headers"
Title "Headers and targets"

Introduction "A node receives an 80-byte header and its computed digest. The header names a parent and carries a four-byte field called **nBits**. This encodes a **target**, an upper bound on the numeric value of a valid header digest. A smaller target is a stricter requirement.

We will check three separate facts. Does the field describe a permitted target? Does the supplied digest meet it? Is this the exact field required for a block extending this parent?

All digests and interval endpoints in these exercises are given. We study how a node checks them. The rules and numerical limits in this world are for Bitcoin mainnet."
