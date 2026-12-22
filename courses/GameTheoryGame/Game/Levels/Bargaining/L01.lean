import Game.Metadata

open GT

World "Bargaining"
Level 1
Title "Reject the threat"

Introduction "Recall the entrant who stays out because the incumbent threatens to fight. In `entrySPE enter fight`, the first condition requires Nash equilibrium of the complete plans. The second requires the incumbent to be best responding after entry, even if the entrant plans to stay out.

The proposed plan is `entrySPE false true`. After entry, fighting pays the incumbent `0` and accommodating pays `2`. Use the deviation to accommodation to refute subgame perfection."

/-- The claim `entrySPE e f` means `pureNash entry e f ∧ colBest entry true f`. The second test fixes entry at `true` to evaluate the incumbent’s plan at the later decision. -/
DefinitionDoc GT.entrySPE as "entrySPE" insert "entrySPE"

Statement : ¬ entrySPE false true := by
  Hint "If the threat were credible, it would have to pass both tests."
  Hint (hidden := true) "To prove the negation, assume the proposed profile satisfies `entrySPE`."
  Hint (hidden := true) "Try `intro h`."
  intro h
  Hint (strict := true) "Look at the incumbent’s decision after entry. Which alternative is better than fighting?"
  Hint (strict := true) (hidden := true) "The second projection `{h}.2` says that every alternative earns at most as much as fighting. Apply it to accommodation, written `false`."
  Hint (strict := true) (hidden := true) "Try `have bad := {h}.2 false`."
  have bad := h.2 false
  Hint "What inequality does the claimed optimality impose on the two actual payoffs?"
  Hint (hidden := true) "Expand the entry table in `{bad}`. The tactic `simp` evaluates the entries and detects the impossible comparison `2 ≤ 0`."
  Hint (hidden := true) "Try `simp [entry] at {bad}`."
  simp [entry] at bad

Conclusion "The threat to fight is not credible. Two more tools are now in your inventory: `omega` finishes linear arithmetic on natural numbers and integers, and `apply h` reduces a goal to the premises of `h`. You will use them later."

NewTactic simp omega apply
NewDefinition GT.entrySPE
