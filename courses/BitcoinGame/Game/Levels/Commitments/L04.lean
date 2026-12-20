import Game.Doc.Blocks

World "Commitments"
Level 4

Title "An odd number of leaves"

Introduction "A **leaf** is one of the starting transaction IDs. At each level group adjacent nodes from left to right. If the level has an odd number of nodes greater than one, duplicate the last node to finish its pair.

Here `pair : Digest → Digest → Digest` takes a left digest and a right digest and returns their parent. For four leaves the root would be `pair (pair a b) (pair c d)`.

`rootOfThree pair a b c` starts with only three leaves. Supply the missing partner `x` for `c` in the final pair. The list of transactions still has only three entries. Only the tree calculation uses a duplicate."

open Bitcoin

Statement (pair : Digest → Digest → Digest) (a b c : Digest) : ∃ x, rootOfThree pair a b c = pair (pair a b) (pair c x) := by
  Hint "Write the bottom row as two adjacent pairs. Which leaf has no partner?"
  Hint (hidden := true) "Choose `{c}` itself for the missing right-hand leaf. Then the two expressions have the same structure for every `pair` function."
  Hint (hidden := true) "Enter `exact ⟨{c}, rfl⟩`."
  exact ⟨c, rfl⟩

NewDefinition Bitcoin.rootOfThree
