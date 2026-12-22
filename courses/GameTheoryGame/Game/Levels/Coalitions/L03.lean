import Game.Metadata

open GT

World "Coalitions"
Level 3
Title "Find a blocking pair"

Introduction "Switch to a matching market with two workers and two firms. Each side has one member labeled `false` and one labeled `true`. Everyone values a partner with the same label at two and a partner with the other label at one.

A matching `pair` assigns worker `w` to firm `pair w`. In this two-by-two market the only one-to-one assignments are identity and swap. Each undoes itself, so the worker assigned to firm `f` is also given by `pair f`.

The crossed matching `fun i => !i` flips the Boolean and assigns everyone the other label. A blocking pair is a worker and a firm who would both strictly prefer each other to their current partners. Find one such pair and verify both strict comparisons in `blocking pair w f`."

/-- In `blocking pair w f`, worker `w` and firm `f` each strictly prefer each other to their assigned partners. A label match is worth two and a mismatch one. We use only identity and swap, so `pair` also gives the inverse assignment. -/
DefinitionDoc GT.blocking as "blocking" insert "blocking"

Statement : ∃ w f, blocking (fun i => !i) w f := by
  Hint "Under the crossed matching everyone has a partner with the other label. Which worker and firm share a label, so that both would rather be matched with each other?"
  Hint (hidden := true) "Pick the worker with label `false` and the firm with that same label."
  Hint (hidden := true) "Try `refine ⟨false, false, ?_⟩`."
  refine ⟨false, false, ?_⟩
  Hint "A proposed match must improve both participants’ assignments."
  Hint (hidden := true) "Expand the two comparisons to see the proposed and current values."
  Hint (hidden := true) "Try `unfold blocking`."
  unfold blocking
  Hint "The worker currently has the other label and so does the firm."
  Hint (hidden := true) "Verify that each side would raise its value from one to two."
  Hint (hidden := true) "Try `decide`."
  decide

NewDefinition GT.blocking
