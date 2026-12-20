import Game.Metadata

open GT

World "Coalitions"
Level 4
Title "A stable matching"

Introduction "Under the identity matching each partner gets a first choice. Prove that no worker and firm can block it."

Statement : ∀ w f, ¬ blocking (fun i => i) w f := by
  Hint "Fix a proposed pair. Unfold the two strict comparisons and check each possible pair."
  intro w f
  unfold blocking
  cases w <;> cases f <;> decide
