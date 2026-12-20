import Game.Doc.Chain

World "Evidence"
Level 3

Title "Read the specification"

Introduction "The final clause of this four-part predicate bounds the coinbase claim. Deduce the bound on newly claimed value for every budget satisfying the predicate."

open Bitcoin

Statement (b : Budget) (ok : Within b) : b.claim - b.fees ≤ subsidy b.height := by
  Hint "Extract `ok.2.2.2` with `have`, then reason about subtraction."
  have cap := ok.2.2.2
  omega

NewDefinition Bitcoin.Within
