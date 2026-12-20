import Game.Metadata

open GT

World "Potential"
Level 3
Title "Why the process stops"

Introduction "After a strictly improving switch in this two-driver game, the roads are different. Prove that neither driver can then improve."

Statement (a b : Bool) (apart : a ≠ b) : (∀ s, cost a b ≤ cost s b) ∧ (∀ t, cost b a ≤ cost t a) := by
  Hint "Split on both occupied roads. The equal cases contradict `apart`. Simplify the remaining costs or check the two alternatives directly."
  cases a <;> cases b <;> simp [cost] at *

Conclusion "In a finite game, strict descent of the potential rules out revisiting a profile. Every sequence of strict improvements must eventually stop."
