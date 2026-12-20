import Game.Doc.Chain

World "Headers"
Level 4

Title "The expected field"

Introduction "A matching parent alone is insufficient. Show that the wrong compact target field fails for any header."

open Bitcoin

Statement (h : Header) (expected : UInt32) (different : h.bits ≠ expected) : extendsTip h.parent expected h = false := by
  Hint "Unfold the comparison with `simp [extendsTip, different]`."
  simp [extendsTip, different]

NewDefinition Bitcoin.extendsTip
