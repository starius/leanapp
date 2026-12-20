import Game.Doc.Transactions

World "Encoding"
Level 3

Title "Find the marker"

Introduction "Use the transaction skeleton `withStack` for wire format only. The first four bytes hold version 2. Find the next two when one witness item is present."

open Bitcoin

Statement : (wire (withStack [[7]])).take 6 = [2,0,0,0,0,1] := by
  Hint "The marker is zero and the witness flag is one."
  rfl

NewDefinition Bitcoin.wire
