import Game.Metadata

open GT

World "Dominance"
Level 1
Title "Defect against either action"

Introduction "Return to the two firms. The table `dilemma r c` gives the row payoff first. Cooperation is `false` and defection is `true`. Against a cooperating column firm the row firm gets `3` by cooperating and `5` by defecting. Against a defecting column firm the corresponding payoffs are `0` and `1`.

Read `∀ c` as “for every possible column action.” Prove that the row firm strictly prefers defection in both cases. This compares two choices by the same firm, so both sides use `.1`."

Statement : ∀ c, (dilemma false c).1 < (dilemma true c).1 := by
  Hint "The opponent’s choice is unknown. Begin with an arbitrary choice, so the proof must work for either one."
  Hint (hidden := true) "The tactic `intro` gives a name to the choice after `∀`. Use `c` for the column action."
  Hint (hidden := true) "Try `intro c`."
  intro c
  Hint "The column action is a Boolean. Which two cases exhaust the possibilities?"
  Hint (hidden := true) "The tactic `cases` on `{c}` gives one goal for cooperation and one for defection."
  Hint (hidden := true) "Try `cases {c}`."
  cases c
  Hint "The column firm cooperates. Compare the first entries in the first column."
  Hint (hidden := true) "The inequality reduces to `3 < 5`."
  Hint (hidden := true) "Try `decide`."
  decide
  Hint "The column firm defects. Compare the first entries in the second column."
  Hint (hidden := true) "The remaining inequality is `0 < 1`."
  Hint (hidden := true) "Try `decide`."
  decide

Conclusion "The row firm prefers defection whatever the other firm does. An action that strictly dominates every other action of its player is called strictly dominant."

NewTactic intro cases
