import Game.Metadata

open GT

World "Repetition"
Level 3
Title "How patient must firms be?"

Introduction "Now the firms may interact forever. A grim-trigger strategy cooperates until either player defects, then defects forever. The discount factor `d` lies between zero and one, excluding one. A higher `d` gives more weight to the future.

We measure a stream by a normalized average. Today has weight `1 - d` and the continuation has weight `d`, so a constant payoff of three every round is worth three. Defecting once while the other cooperates gives five now and one each round thereafter.

The condition `grimOK d` asks whether `5 * (1 - d) + d * 1 ≤ 3`. Prove that this one-time deviation is unprofitable exactly when `d` is at least one half. A tie counts as no gain."

/-- With discount `d`, cooperating forever pays a normalized `3`. Defecting once then facing perpetual mutual defection pays `5 * (1-d) + d * 1`. -/
DefinitionDoc GT.grimOK as "grimOK" insert "grimOK"

Statement (d : ℚ) (lo : 0 ≤ d) (hi : d < 1) : grimOK d ↔ 1/2 ≤ d := by
  Hint "Compare the immediate gain from defection with its future cost."
  Hint (hidden := true) "Expand the name to see the discounted inequality."
  Hint (hidden := true) "Try `unfold grimOK`."
  unfold grimOK
  Hint "An exact threshold needs both directions."
  Hint (hidden := true) "Separate the two implications of `↔`."
  Hint (hidden := true) "Try `constructor`."
  constructor
  Hint "Suppose the one-time deviation brings no gain. How patient must the firm be?"
  Hint (hidden := true) "Introduce the no-gain inequality as a hypothesis."
  Hint (hidden := true) "Try `intro h`."
  intro h
  Hint "The deviation payoff simplifies to `5 - 4*d`."
  Hint (hidden := true) "Rearrange its upper bound of three to get the lower bound on patience."
  Hint (hidden := true) "Try `linarith`."
  linarith
  Hint "Now suppose the firm is at least this patient."
  Hint (hidden := true) "Assume the bound on `d` and aim for the original incentive condition."
  Hint (hidden := true) "Try `intro h`."
  intro h
  Hint "Every increase in patience reduces the appeal of one-time defection."
  Hint (hidden := true) "Combine the lower bound with the expanded payoff formula."
  Hint (hidden := true) "Try `linarith`."
  linarith

NewDefinition GT.grimOK
