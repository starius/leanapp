import Game.Metadata

open GT

World "Coalitions"
Level 3
Title "Find a blocking pair"

Introduction "Two workers and two firms each prefer a partner with the same label. Under the crossed matching everyone gets the opposite label. Find a worker and a firm who both prefer each other."

/-- A worker and firm block a matching if each strictly prefers the other to their assigned partner. The two possible bijections of Boolean labels are their own inverses. -/
DefinitionDoc GT.blocking as "blocking" insert "blocking"

Statement : ∃ w f, blocking (fun i => !i) w f := by
  Hint "Give two identical labels. Unfold `blocking` to compare both sides of the proposed match."
  refine ⟨false, false, ?_⟩
  unfold blocking
  decide

NewDefinition GT.blocking
