import Game.Metadata

open GT

World "Correlation"
Level 5
Title "An unhelpful mediator"

Introduction "Now the mediator always suggests different places. The new rule `fun r c => if r = c then 0 else 1/2` puts probability one half on each mismatch and zero on each match.

The goal `¬ obey …` asks you to refute the row friend’s incentive condition. If the other friend obeys, what can you infer from a park recommendation? A single message with a profitable replacement disproves a claim about every message and replacement."

Statement : ¬ obey (fun r c => if r = c then 0 else 1/2) := by
  Hint "Imagine that following this new mediator were optimal. What would that imply for the park message?"
  Hint (hidden := true) "Introduce the supposed obedience condition to derive a contradiction."
  Hint (hidden := true) "Try `intro h`."
  intro h
  Hint "If you hear park, where will the other friend go?"
  Hint (hidden := true) "Test a café visit instead. The tactic `specialize` replaces the universal condition with its instance at your recommendation, then your alternative."
  Hint (hidden := true) "Try `specialize {h} false true`."
  specialize h false true
  Hint "The change makes you meet for sure instead of missing for sure."
  Hint (hidden := true) "Evaluating the alleged comparison in `{h}` gives the impossible inequality `1/2 ≤ 0`."
  Hint (hidden := true) "Try `norm_num [meetPay] at {h}`."
  norm_num [meetPay] at h

Conclusion "The second device also makes the messages depend on each other: they always differ. But it makes disobedience profitable. Correlation alone tells us how the messages depend on each other. Incentives tell us whether the device supports an equilibrium."

NewTactic specialize
