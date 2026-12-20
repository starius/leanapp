import Game.Play

open GT

World "FiniteGames"
Level 3
Title "Assemble a counterstrategy"

Introduction "The hypothesis `∀ a, ∃ b, win a b = false` says every opening has a defeating reply. The order matters. It allows different replies after different openings. It does not say that one fixed reply beats both openings.

To prove `secondCan win`, turn these two available replies into a single strategy function. For instance, if copying defeats both openings, the function must return `false` after `false` and `true` after `true`. In an arbitrary table we will read the appropriate replies from `h`."

/-- Given `h : ∀ a, ∃ b, win a b = false`, the result `assemble_replies win h` constructs a winning strategy for II by choosing an answer for each of the two openings. -/
TheoremDoc assemble_replies as "assemble_replies" in "Strategies"

Statement assemble_replies (win : Bool → Bool → Bool) (h : ∀ a, ∃ b, win a b = false) : secondCan win := by
  Hint (strict := true) "Start with the response needed after I opens with `false`."
  Hint (strict := true) (hidden := true) "The fact `h false` is an existence claim. Extract a reply and its guarantee."
  Hint (strict := true) (hidden := true) "Try `rcases h false with ⟨b, hb⟩`."
  rcases h false with ⟨b, hb⟩
  Hint (strict := true) "The response to the other opening could be different."
  Hint (strict := true) (hidden := true) "Unpack `h true` under two fresh names."
  Hint (strict := true) (hidden := true) "Try `rcases h true with ⟨c, hc⟩`."
  rcases h true with ⟨c, hc⟩
  Hint "How can one function remember which reply goes with each opening?"
  Hint (hidden := true) "In `if a then … else …` the first branch handles `true` and the second handles `false`. Put `{c}` first."
  Hint (hidden := true) "Try `refine ⟨fun a => if a then {c} else {b}, ?_⟩`."
  refine ⟨fun a => if a then c else b, ?_⟩
  Hint "A strategy must work for every opening I might choose."
  Hint (hidden := true) "Introduce an arbitrary opening."
  Hint (hidden := true) "Try `intro a`."
  intro a
  Hint "Which part of the strategy applies depends on the observed bit."
  Hint (hidden := true) "Separate the two openings so the conditional can evaluate."
  Hint (hidden := true) "Try `cases {a}`."
  cases a
  Hint "A `false` opening selects the second branch of the conditional."
  Hint (hidden := true) "Use the guarantee for the reply `{b}`."
  Hint (hidden := true) "Try `exact {hb}`."
  exact hb
  Hint "A `true` opening selects the first branch."
  Hint (hidden := true) "Use the guarantee for `{c}`."
  Hint (hidden := true) "Try `exact {hc}`."
  exact hc
