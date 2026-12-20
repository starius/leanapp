import Game.Doc.Wire

World "Bytes"
Level 4

Title "Fixed width"

Introduction "A transaction amount always takes eight bytes, even when its value is small. Use the size rule on an arbitrary word."

open Bitcoin

Statement (amount : BitVec 64) : (little 8 amount).length = 8 := by
  Hint "Supply the width and the word to `little_size` using `exact`."
  exact little_size 8 amount

NewTactic exact

NewTheorem Bitcoin.little_size
