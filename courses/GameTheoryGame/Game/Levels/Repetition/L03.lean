import Game.Metadata

open GT

World "Repetition"
Level 3
Title "How patient must firms be?"

Introduction "Under grim trigger a defection brings permanent punishment. With `0 ≤ d < 1` each current payoff has weight `1-d` and the remaining stream has weight `d`. Find exactly when a one-time defection on the cooperative path is unprofitable."

/-- With discount `d`, cooperating forever pays a normalized `3`. Defecting once then facing perpetual mutual defection pays `5 * (1-d) + d * 1`. -/
DefinitionDoc GT.grimOK as "grimOK" insert "grimOK"

Statement (d : ℚ) (lo : 0 ≤ d) (hi : d < 1) : grimOK d ↔ 1/2 ≤ d := by
  Hint "Unfold `grimOK`. Split the equivalence and use `linarith` in both directions."
  unfold grimOK
  constructor <;> intro h <;> linarith

NewDefinition GT.grimOK
