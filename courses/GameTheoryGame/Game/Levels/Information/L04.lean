import Game.Metadata

open GT

World "Information"
Level 4
Title "When memory fails"

Introduction "A driver is asked the same yes-or-no question twice but forgets the first visit. This is a simple version of what game theorists call the absent-minded driver, after Piccione and Rubinstein. The two visits form one information set. A mixed strategy draws a complete pure plan in advance. With probability `p` it always says yes and otherwise always says no. Either plan gives probability zero of two different answers.

A behavioral strategy randomizes at each visit. Suppose it flips a fresh fair coin each time. Conditional on either first answer, the next answer differs with probability `1/2`. In each lottery below the prizes are themselves probabilities of disagreement. Prove the fresh draws yield a larger chance of disagreement."

Statement (p : ℚ) (hp : prob p) : lottery p 0 0 = 0 ∧ lottery (1/2) (1/2) (1/2) > lottery p 0 0 := by
  Hint "Compare the two ways of randomizing by asking when the answers can differ."
  Hint (hidden := true) "First show disagreement is impossible under a single plan drawn in advance."
  Hint (hidden := true) "Try `constructor`."
  constructor
  Hint "Either complete plan repeats one answer."
  Hint (hidden := true) "Both weighted terms contain a factor of zero, for every `p`."
  Hint (hidden := true) "Try `norm_num [lottery]`."
  norm_num [lottery]
  Hint "With fresh draws, averaging over the first answer still leaves a positive chance of disagreement."
  Hint (hidden := true) "Expand both lotteries and compare one half with zero."
  Hint (hidden := true) "Try `norm_num [lottery]`."
  norm_num [lottery]

Conclusion "Kuhn’s theorem says that in finite games with perfect recall, every mixed strategy has a behavioral strategy with the same distribution over outcomes, and vice versa. This driver lacks perfect recall, and a behavioral strategy achieves something no mixed strategy can."
