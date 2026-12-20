import Game.Metadata

open GT

World "PureNash"
Level 4
Title "Stag hunt"

Introduction "Each hunter chooses stag (`false`) or hare (`true`). Hunting hare guarantees `2`. Stag pays `4` together and `0` alone. Prove exactly the matching choices are equilibria."

/-- Two hunters can hunt stag together for `4` each. A lone stag hunter gets `0`. Hunting hare pays `2` regardless. -/
DefinitionDoc GT.assurance as "assurance" insert "assurance"

Statement (r c : Bool) : pureNash assurance r c ↔ r = c := by
  Hint "Expose all inequalities with `unfold pureNash rowBest colBest`. Then split on both actions."
  unfold pureNash rowBest colBest
  cases r <;> cases c <;> decide

NewTactic unfold
NewDefinition GT.assurance
