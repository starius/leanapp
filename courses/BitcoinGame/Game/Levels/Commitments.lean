import Game.Levels.Commitments.L01
import Game.Levels.Commitments.L02
import Game.Levels.Commitments.L03
import Game.Levels.Commitments.L04
import Game.Levels.Commitments.L05

World "Commitments"
Title "Inside a block"

Introduction "A block starts with a short **header**, then a CompactSize transaction count and the ordered transactions. The first transaction is the coinbase. How can a short header refer to an entire list?

A **commitment** records a digest computed from data so that a node can later recompute it and check for a match. This works because nobody can feasibly find different data with the same SHA-256 digest. The course takes that as a given and never proves it. Bitcoin groups transaction IDs in a tree. Each parent is a digest of two child digests. The last remaining digest is the **Merkle root** stored in the header.

The basic IDs leave witness data out. An additional commitment in the coinbase can cover the witnesses. In these exercises the relevant hash functions and comparisons are supplied."
