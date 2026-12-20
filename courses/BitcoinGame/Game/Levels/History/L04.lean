import Game.Doc.Chain

World "History"
Level 4

Title "Buried deployments"

Introduction "Strict DER, CLTV, CSV and NULLDUMMY have separate mainnet activation heights. Compare the flags immediately before and at 481,824."

open Bitcoin

Statement : (replayFlags 481823 0).checkSequenceVerify = true ∧ (replayFlags 481823 0).nullDummy = false ∧ (replayFlags 481824 0).nullDummy = true := by
  Hint "CSV was already active. NULLDUMMY joined with SegWit."
  decide

NewDefinition Bitcoin.replayFlags
