import Game.Doc.Chain

World "Histories"
Level 4

Title "Shorter can win"

Introduction "The first candidate has two blocks and 201 work units. Its valid rival has three blocks and 200 units. Which one is preferred?"

open Bitcoin

Statement : preferred ⟨2,201,true⟩ ⟨3,200,true⟩ := by
  Hint "Unfold `preferred` and use `decide` on the concrete comparison."
  unfold preferred
  decide

NewDefinition Bitcoin.preferred
