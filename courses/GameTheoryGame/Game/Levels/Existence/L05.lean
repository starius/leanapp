import Game.Levels.Existence.L04

open GT

World "Existence"
Level 5
Title "Two players at a fixed point"

Introduction "At a candidate profile `(p,q)`, let `x,y` be the row player’s action payoffs against `q` and `z,w` the column player’s action payoffs against `p`. Assuming each adjustment leaves its probability unchanged, rule out every unilateral mixed deviation."

Statement (p q x y z w : ℝ) (hp : 0 ≤ p ∧ p ≤ 1) (hq : 0 ≤ q ∧ q ≤ 1)
    (row : adjust p x y = p) (col : adjust q z w = q) :
    (∀ a, 0 ≤ a ∧ a ≤ 1 → blend a x y ≤ blend p x y) ∧
    (∀ b, 0 ≤ b ∧ b ≤ 1 → blend b z w ≤ blend q z w) := by
  Hint "Use `fixedBest p x y hp row` to obtain the two row bounds and `mixed_bound` to combine them. Repeat for the column player."
  constructor
  · intro a ha
    have h := fixedBest p x y hp row
    exact mixed_bound a x y _ ha h.1 h.2
  · intro b hb
    have h := fixedBest q z w hq col
    exact mixed_bound b z w _ hb h.1 h.2

Conclusion "This proves the step from a fixed point to equilibrium in a two-action game. Establishing that a fixed point exists also requires continuity, a nonempty compact convex domain and a fixed-point theorem."

NewTheorem GT.fixedBest mixed_bound
