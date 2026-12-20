import Game.Doc.Script

World "Tokens"
Level 3

Title "Every step consumes bytes"

Introduction "Prove that even reading an instruction with no payload shortens the remaining program."

open Bitcoin

Statement (op : UInt8) (bs rest : Bytes) (token : Instruction) (h : readToken op bs = some (token, rest)) : rest.length < (op :: bs).length := by
  Hint "Apply the progress rule `fewer` to the successful read."
  exact fewer h

NewTheorem Bitcoin.fewer
