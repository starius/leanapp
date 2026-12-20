import Game.Doc.Chain

World "Histories"
Level 5

Title "Work cannot excuse invalidity"

Introduction "Show that an invalid chain with more accumulated work cannot displace a valid candidate."

open Bitcoin

Statement : preferred ⟨2,201,true⟩ ⟨4,500,false⟩ := by
  Hint "The comparison with the rival is conditional on its validity."
  unfold preferred
  decide
