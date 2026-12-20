import Game.Metadata

open GT

World "Bargaining"
Level 4
Title "Solve the bargaining tree"

Introduction "Find a proposal and a complete plan for the responder. Verify optimality at both response nodes and at the initial proposal."

/-- Check the responder after every offer and the proposer against all alternative offers under the same response plan. -/
DefinitionDoc GT.bargaining as "bargaining" insert "bargaining"

Statement : ∃ offer plan, bargaining offer plan := by
  Hint "The responder always accepts. The proposer then keeps more by offering `2`. Supply both witnesses and check all alternatives."
  refine ⟨false, fun _ => true, ?_⟩
  constructor
  · intro o a
    cases o <;> cases a <;> decide
  · intro o
    cases o <;> decide

NewDefinition GT.bargaining
