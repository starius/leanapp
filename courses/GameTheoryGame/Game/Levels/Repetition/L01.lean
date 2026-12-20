import Game.Metadata

open GT

World "Repetition"
Level 1
Title "The last round"

Introduction "The firms are playing their last round. Write `stageScore a b` for the row firm’s payoff when its own action is `a` and the other firm’s is `b`. Cooperation is `false` and defection is `true`.

Mutual cooperation pays three each, mutual defection one each. A lone defector gets five while the cooperator gets zero. Past earnings are fixed and there is no later punishment. Prove that defection pays the row firm strictly more for either possible action `b`."

/-- The function `stageScore a b` gives the first component of `dilemma a b` in one round. The row player chooses `a` and its opponent chooses `b`. Defection is `true`. -/
DefinitionDoc GT.stageScore as "stageScore" insert "stageScore"

Statement (b : Bool) : stageScore false b < stageScore true b := by
  Hint "Can anything the other firm does today reverse the comparison?"
  Hint (hidden := true) "Separate the cases where the other firm cooperates and where it defects."
  Hint (hidden := true) "Try `cases b`."
  cases b
  Hint "Against cooperation the row firm can take the one-time gain."
  Hint (hidden := true) "Compare three for cooperating with five for defecting."
  Hint (hidden := true) "Try `decide`."
  decide
  Hint "Against defection the row firm avoids the worst outcome by defecting."
  Hint (hidden := true) "Compare zero with one."
  Hint (hidden := true) "Try `decide`."
  decide

NewDefinition GT.stageScore
