import Game.Doc.Chain

World "Headers"
Level 4

Title "The expected field"

Introduction "A header cannot choose its own standard of difficulty. A node uses the previous chain to determine the exact nBits field expected at this height.

`extendsTip parentID expected h` checks two equalities. The candidate header `h` must name `parentID` in its `.parent` field and store `expected` in its `.bits` field. This small test leaves the digest and time checks to other steps.

By passing `h.parent` we guarantee the first equality. The hypothesis `different : h.bits ≠ expected` says the second equality fails. Prove rejection for **every** header with that mismatch."

open Bitcoin

Statement (h : Header) (expected : UInt32) (different : h.bits ≠ expected) : extendsTip h.parent expected h = false := by
  Hint "Even a perfect parent match cannot repair the wrong target field."
  Hint (hidden := true) "Open `extendsTip` with `simp`. Include the hypothesis `{different}` so Lean can simplify the second comparison too."
  Hint (hidden := true) "Enter `simp [extendsTip, {different}]`."
  simp [extendsTip, different]

NewDefinition Bitcoin.extendsTip
