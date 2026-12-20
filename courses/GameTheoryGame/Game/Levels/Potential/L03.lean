import Game.Metadata

open GT

World "Potential"
Level 3
Title "Why the process stops"

Introduction "A driver who strictly improves must go from a shared road costing two to an empty road costing one. Suppose the drivers are now apart, expressed by `apart : a ≠ b`.

Check a Nash equilibrium in costs. The first driver cannot lower `cost a b` by changing to any `s`. For the second driver we reverse the arguments and compare `cost b a` with every `cost t a`. In each inequality the current cost is on the smaller side because both drivers prefer lower costs."

Statement (a b : Bool) (apart : a ≠ b) : (∀ s, cost a b ≤ cost s b) ∧ (∀ t, cost b a ≤ cost t a) := by
  Hint "Can either driver do better than traveling alone?"
  Hint (hidden := true) "Separate the two tests for a profitable move."
  Hint (hidden := true) "Try `constructor`."
  constructor
  Hint "Keep the second driver on `b`."
  Hint (hidden := true) "Name a candidate road for the first driver."
  Hint (hidden := true) "Try `intro s`."
  intro s
  Hint "The first driver pays one now and can only keep that cost or raise it."
  Hint (hidden := true) "Check the road choices. The suffix `at *` simplifies the assumptions too, excluding equal starting roads via `apart`."
  Hint (hidden := true) "Try `cases a <;> cases b <;> cases {s} <;> simp [cost] at *`."
  cases a <;> cases b <;> cases s <;> simp [cost] at *
  Hint "Now keep the first driver on `a`."
  Hint (hidden := true) "Introduce a possible choice by the second driver."
  Hint (hidden := true) "Try `intro t`."
  intro t
  Hint "The second driver also pays the minimum possible cost while alone."
  Hint (hidden := true) "Check each choice, using `apart` to discard impossible starting profiles."
  Hint (hidden := true) "Try `cases a <;> cases b <;> cases {t} <;> simp [cost] at *`."
  cases a <;> cases b <;> cases t <;> simp [cost] at *

Conclusion "A strictly improving move lowers the potential, so a sequence of such moves cannot revisit a profile. In a finite game with this property the process must stop. Here just one improvement already separates the drivers."
