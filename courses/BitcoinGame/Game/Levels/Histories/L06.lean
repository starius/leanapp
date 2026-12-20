import Game.Doc.Chain

World "Histories"
Level 6

Title "Equal work leaves a choice"

Introduction "What if each candidate qualifies against the other? The hypotheses `h : preferred a b` and `k : preferred b a` package two facts each.

- `h.1` says that `a` is valid.
- `h.2` takes evidence that `b` is valid and gives `b.work ≤ a.work`.
- `k` supplies the same two facts with the roles reversed.

Prove that the work totals are equal. The branches can still contain different blocks. Use `have` to record each inequality before combining them."

open Bitcoin

Statement (a b : Candidate) (h : preferred a b) (k : preferred b a) : a.work = b.work := by
  Hint (strict := true) "To use the second part of the first preference, supply the validity proof from the reverse preference."
  Hint (strict := true) (hidden := true) "The expression `{h}.2 {k}.1` gives the bound on the second candidate’s work. Record it as a new fact."
  Hint (strict := true) (hidden := true) "Enter `have ha := {h}.2 {k}.1`."
  have ha := h.2 k.1
  Hint (strict := true) "You now have one work comparison. Reverse the roles of the two preferences."
  Hint (strict := true) (hidden := true) "Give the first candidate’s validity to the conditional in `{k}.2`. Save the result under a different name."
  Hint (strict := true) (hidden := true) "Enter `have hb := {k}.2 {h}.1`."
  have hb := k.2 h.1
  Hint (strict := true) "One work total is at least the other in both directions."
  Hint (strict := true) (hidden := true) "Use linear arithmetic to turn the two opposite inequalities into equality."
  Hint (strict := true) (hidden := true) "Enter `omega`."
  omega

Conclusion "Equal work does not determine a unique history. Our proof says exactly what the two-way preference implies, leaving any local tie-breaking rule unspecified."
