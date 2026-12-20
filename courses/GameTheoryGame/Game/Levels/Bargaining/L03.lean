import Game.Metadata

open GT

World "Bargaining"
Level 3
Title "Accept either offer?"

Introduction "A proposer can offer the responder `2` or `3` from a pie of `6`. Rejection ends bargaining at `(1,1)`. Check the responder’s incentive at both possible offers."

/-- Offer `false` proposes `(4,2)`. Offer `true` proposes `(3,3)`. Rejection leaves a final fallback of `(1,1)`. -/
DefinitionDoc GT.splitPie as "splitPie" insert "splitPie"

Statement : ∀ o, (splitPie o false).2 < (splitPie o true).2 := by
  Hint "For each offer compare the second payoff under rejection and acceptance."
  intro o
  cases o <;> decide

NewDefinition GT.splitPie
