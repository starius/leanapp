import Game.Metadata

open GT

World "Coalitions"
Level 4
Title "A stable matching"

Introduction "A matching is stable when it has no blocking pair. In the identity matching `fun i => i` every worker and firm is assigned a partner with the same label, worth two.

Show that no proposed worker `w` and firm `f` both gain strictly from pairing. The quantifiers include the partners already assigned to each other. They cannot block by simply keeping the same value."

Statement : ∀ w f, ¬ blocking (fun i => i) w f := by
  Hint "Stability must survive every proposed pairing."
  Hint (hidden := true) "Name an arbitrary worker."
  Hint (hidden := true) "Try `intro w`."
  intro w
  Hint "That worker could propose to either firm."
  Hint (hidden := true) "Name an arbitrary firm."
  Hint (hidden := true) "Try `intro f`."
  intro f
  Hint "What would each side have to beat to gain from leaving?"
  Hint (hidden := true) "Expose the two strict comparisons under the negation."
  Hint (hidden := true) "Try `unfold blocking`."
  unfold blocking
  Hint "Each side already receives the highest possible value."
  Hint (hidden := true) "Verify the four pairs. A match gives equality at best, and a mismatch pays less."
  Hint (hidden := true) "Try `cases {w} <;> cases {f} <;> decide`."
  cases w <;> cases f <;> decide

Conclusion "A core allocation survives outside offers to coalitions. A stable matching survives mutually beneficial offers between a worker and a firm. The possible departures differ, so each test must specify who can leave together and what they can obtain."
