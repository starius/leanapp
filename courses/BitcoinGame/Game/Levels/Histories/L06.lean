import Game.Doc.Chain

World "Histories"
Level 6

Title "Equal work leaves a choice"

Introduction "If each candidate is preferred over the other, prove they have equal work. Their histories and a node’s local tie break can still differ."

open Bitcoin

Statement (a b : Candidate) (h : preferred a b) (k : preferred b a) : a.work = b.work := by
  Hint "From `h.2 k.1` get one inequality. Reverse the roles for the other, then combine them."
  have ha := h.2 k.1
  have hb := k.2 h.1
  omega
