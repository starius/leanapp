import Game.Metadata

open GT

World "Information"
Level 4
Title "When memory fails"

Introduction "A driver visits the same information set twice without remembering the first visit. A mixed plan chooses one constant answer at the start, so the two answers agree. A behavioral strategy tosses a fresh fair coin on each visit. Compare the probabilities of different answers under the two rules."

Statement (p : ℚ) (hp : prob p) : lottery p 0 0 = 0 ∧ lottery (1/2) (1/2) (1/2) > lottery p 0 0 := by
  Hint "Condition on the first answer. Either way the second answer differs with probability `1/2`."
  constructor <;> norm_num [lottery]

Conclusion "Perfect recall is a key hypothesis in the usual equivalence of mixed and behavioral strategies in finite games. This driver forgets a previous visit."
