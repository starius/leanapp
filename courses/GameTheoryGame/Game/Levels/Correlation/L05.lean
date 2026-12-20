import Game.Metadata

open GT

World "Correlation"
Level 5
Title "An unhelpful mediator"

Introduction "Suppose instead the mediator always recommends different venues, in either order with probability one half. Refute obedience by choosing a profitable response to a particular recommendation."

Statement : ¬ obey (fun r c => if r = c then 0 else 1/2) := by
  Hint "Assume obedience and specialize to recommendation `false` and replacement `true`. The resulting inequality is false."
  intro h
  specialize h false true
  norm_num [meetPay] at h

NewTactic specialize
