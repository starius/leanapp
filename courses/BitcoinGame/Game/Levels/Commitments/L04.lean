import Game.Doc.Blocks

World "Commitments"
Level 4

Title "An odd number of leaves"

Introduction "A Merkle level with an odd number of entries duplicates the last one for pairing. Given three IDs and the pair hash, identify the two parent nodes."

open Bitcoin

Statement (pair : Digest → Digest → Digest) (a b c : Digest) : ∃ x, rootOfThree pair a b c = pair (pair a b) (pair c x) := by
  Hint "Expand one level of pairing. The left and right positions matter."
  exact ⟨c, rfl⟩
