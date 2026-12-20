import Game.Metadata

open GT

World "Bargaining"
Level 1
Title "Reject the threat"

Introduction "Refute subgame perfection of the threat to fight. Use the subgame after entry even though the proposed outcome is no entry."

/-- Subgame perfection here means Nash at the root and an optimal incumbent action in the subgame following entry. -/
DefinitionDoc GT.entrySPE as "entrySPE" insert "entrySPE"

Statement : ¬ entrySPE false true := by
  Hint "Assume the plan is credible. Its second condition lets you compare fighting with accommodation using `h.2 false`."
  intro h
  have bad := h.2 false
  simp [entry] at bad

NewTactic simp omega apply
NewDefinition GT.entrySPE
