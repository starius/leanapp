import Game.Metadata

open GT

World "Repetition"
Level 2
Title "One step earlier"

Introduction "Move back one round. Suppose both firms will defect tomorrow after every possible history. The earnings still to come are the continuation payoff. Under this assumption, today’s action cannot change it.

The same natural number `future` is therefore added to both options. Show that today’s strict incentive to defect survives for any such amount and for either action `b` of the other firm. This is the step that lets backward induction move to an earlier round."

Statement (b : Bool) (future : ℕ) : stageScore false b + future < stageScore true b + future := by
  Hint "The continuation cancels from the comparison. Which present payoffs need to be compared?"
  Hint (hidden := true) "Consider the other firm’s two possible actions."
  Hint (hidden := true) "Try `cases b`."
  cases b
  Hint "The other firm cooperates. Does adding the same amount change the order of three and five?"
  Hint (hidden := true) "Expand `stageScore` and the table `dilemma` with `simp`. Use `omega` on any remaining natural-number arithmetic."
  Hint (hidden := true) "Try `simp [stageScore, dilemma] <;> omega`."
  simp [stageScore, dilemma] <;> omega
  Hint "Now the other firm defects. Both sides still include the identical future payoff."
  Hint (hidden := true) "Simplify the two entries, then let `omega` handle any remaining comparison."
  Hint (hidden := true) "Try `simp [stageScore, dilemma] <;> omega`."
  simp [stageScore, dilemma] <;> omega

Conclusion "Apply this step to the last round, then to the round before it, and so on back to the first. In the finitely repeated dilemma with a known final round, subgame perfection requires defection in every round. What changes if the firms know of no final round?"
