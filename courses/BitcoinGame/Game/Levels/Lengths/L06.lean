import Game.Doc.Wire

World "Lengths"
Level 6

Title "A unique count"

Introduction "If two counts have identical encodings, reading them with the same suffix must recover equal numbers. Establish the first read with `have`, then rewrite it."

open Bitcoin

Statement (a b : UInt64) (tail : Bytes) (same : compact a = compact b) : a = b := by
  Hint "Start with `have h := read_compact a tail`. Rewrite the encoding using `same` and compare the two `some` results."
  have h := read_compact a tail
  rw [same, read_compact] at h
  cases h
  rfl

NewTactic «have» rw cases

NewTheorem Bitcoin.read_compact
