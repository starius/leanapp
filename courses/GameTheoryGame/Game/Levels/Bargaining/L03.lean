import Game.Metadata

open GT

World "Bargaining"
Level 3
Title "Accept either offer?"

Introduction "Two people can split a pie worth six. The proposer moves first. Offering the responder two units, coded `false`, proposes `(4, 2)`. Offering three, coded `true`, proposes `(3, 3)`. A rejection ends the negotiation with one unit each. A game in which one player makes a single take-it-or-leave-it offer like this is called an ultimatum game.

In `splitPie o accept` the second input is `true` to accept offer `o` and `false` to reject it. The responder earns the second payoff. Is acceptance strictly better at each possible offer, including one the proposer might never make?"

/-- The pair `splitPie offer accept` lists the proposer’s share first. If offer `false` (two for the responder) is accepted, the split is `(4, 2)`. If offer `true` (three) is accepted, it is `(3, 3)`. Rejecting either offer gives `(1, 1)`. -/
DefinitionDoc GT.splitPie as "splitPie" insert "splitPie"

Statement : ∀ o, (splitPie o false).2 < (splitPie o true).2 := by
  Hint "Solve the last decision first. The responder knows which offer was made."
  Hint (hidden := true) "Start with an arbitrary offer."
  Hint (hidden := true) "Try `intro o`."
  intro o
  Hint "What are the two amounts the responder might be offered?"
  Hint (hidden := true) "Consider each Boolean offer separately."
  Hint (hidden := true) "Try `cases {o}`."
  cases o
  Hint "With the smaller offer, compare rejection with acceptance."
  Hint (hidden := true) "The responder gets one on rejection and two on acceptance."
  Hint (hidden := true) "Try `decide`."
  decide
  Hint "With the larger offer the rejection payoff stays the same."
  Hint (hidden := true) "Check that one is less than three."
  Hint (hidden := true) "Try `decide`."
  decide

NewDefinition GT.splitPie
