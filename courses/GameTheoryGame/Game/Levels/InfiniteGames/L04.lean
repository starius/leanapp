import Game.Play

open GT

World "InfiniteGames"
Level 4
Title "Eventual success"

Introduction "Player I wins if `7` appears anywhere. The time of success is unbounded, but every winning run has a finite certificate. Prove that this payoff set is open."

Statement : openPayoff (fun x => ∃ n, x n = 7) := by
  Hint "Extract a successful position `n`. A prefix of length `n+1` includes that position. Use the same witness for every extension."
  intro x hx
  rcases hx with ⟨n, hit⟩
  refine ⟨n+1, ?_⟩
  intro y agree
  refine ⟨n, ?_⟩
  rw [agree n (by omega)]
  exact hit

Conclusion "Open and closed games are determined. Martin’s theorem extends this to Borel payoff sets in ZFC. The axiom of determinacy asserts a winning strategy for one player for every payoff set of infinite sequences of natural numbers. This conflicts with full choice. We have proved openness of examples and have assumed no such axiom."
