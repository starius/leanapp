import Game.Doc.Script

World "Machine"
Level 6

Title "An extra argument"

Introduction "Legacy multisignature checking consumes one extra stack item. Since BIP147 it must be empty. Test a nonempty dummy below zero key and signature counts."

open Bitcoin

Statement : execute [174] [[],[],[1]] = .error .sigNullDummy := by
  Hint "The final item is the dummy. Check the exact error with `decide +kernel`."
  decide +kernel
