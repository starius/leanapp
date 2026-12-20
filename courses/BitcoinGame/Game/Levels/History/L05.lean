import Game.Doc.Chain

World "History"
Level 5

Title "Activation and replay"

Introduction "Taproot activated at height 709,632. Core v28.0 normally sets its script flag even for earlier blocks, with a particular exception at 692,261. Compare the historical threshold and the replay flags."

open Bitcoin

Statement : deploymentHeight 692261 = false ∧ (replayFlags 692261 0).taproot = true ∧ (replayFlags 692261 tapException).taproot = false := by
  Hint "The zero hash stands for a nonexceptional case. The exception is keyed by hash."
  decide
