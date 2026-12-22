import Game.Metadata

open GT

World "Correlation"
Level 4
Title "Both players must obey"

Introduction "A correlated equilibrium requires both friends to want to obey. The test `obey` expects the person’s own recommendation first. For the row friend the law is simply `device`. For the column friend we reverse the inputs, using `fun c r => device r c`. This is the same table read by columns.

Check both incentive conditions. Each friend earns one for meeting and zero for missing. Together with the probability checks, this proves that the device gives a correlated equilibrium."

Statement : obey device ∧ obey (fun c r => device r c) := by
  Hint "A recommendation system can fail even if one player always wants to obey."
  Hint (hidden := true) "Separate the two players’ incentive tests."
  Hint (hidden := true) "Try `constructor`."
  constructor
  Hint "Begin with the row friend’s information."
  Hint (hidden := true) "Name the row recommendation."
  Hint (hidden := true) "Try `intro r`."
  intro r
  Hint "Keep the message fixed when testing a change of action."
  Hint (hidden := true) "Introduce the row friend’s alternative."
  Hint (hidden := true) "Try `intro a`."
  intro a
  Hint "Only matching messages have positive probability."
  Hint (hidden := true) "Compare both actions after each row message by evaluating the distribution and meeting payoff."
  Hint (hidden := true) "Try `cases {r} <;> cases {a} <;> norm_num [device, meetPay]`."
  cases r <;> cases a <;> norm_num [device, meetPay]
  Hint "Now the column friend reads the table in the other direction."
  Hint (hidden := true) "Introduce the column recommendation."
  Hint (hidden := true) "Try `intro c`."
  intro c
  Hint "Hold that recommendation fixed while testing a different response."
  Hint (hidden := true) "Name the column friend’s alternative."
  Hint (hidden := true) "Try `intro b`."
  intro b
  Hint "The only positive entry in each column also recommends matching places."
  Hint (hidden := true) "Check all four comparisons for the column friend."
  Hint (hidden := true) "Try `cases {c} <;> cases {b} <;> norm_num [device, meetPay]`."
  cases c <;> cases b <;> norm_num [device, meetPay]

Conclusion "The mediator uses two outcomes with positive probability, and each friend’s recommendation predicts the other’s action. Compare independent play: if each friend picks a place by a fair coin, they meet only half the time, so each expects `1/2`. The mediator raises this to `1`. Here the mediator simply chooses between the two pure Nash equilibria. In some versions of Chicken, a game in which each of two drivers wants the other to swerve but a crash is worst for both, private recommendations can give the players a higher total expected payoff than any lottery over pure Nash equilibria."
