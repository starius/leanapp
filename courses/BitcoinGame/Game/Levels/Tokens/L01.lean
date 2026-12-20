import Game.Doc.Script

World "Tokens"
Level 1

Title "Data or instruction?"

Introduction "A single parsed instruction is called a **token**. Its two fields are the opcode and any attached bytes. For opcodes 1 through 75, the opcode itself is the number of following bytes to take as **one** item.

`readToken op bs` receives the first byte separately from the rest of the program. For example, `readToken 1 [82, 147]` gives `some (⟨1, [82]⟩, [147])`. The pair contains a token and an unused suffix, just as a successful number read contained a number and a suffix.

Now the opcode is 2. Check that the data bytes `0x52` and `0x53` belong to this token while `0x93`, or 147, remains for the next instruction."

open Bitcoin

Statement : readToken 2 [0x52, 0x53, 0x93] = some (⟨2, [82, 83]⟩, [147]) := by
  Hint "The opcode fixes how many bytes to remove from the front of the remaining list."
  Hint (hidden := true) "The token contains 2 and the list `[82, 83]`. Only `[147]` remains. Check the complete pair by computation."
  Hint (hidden := true) "Enter `rfl`."
  rfl

NewDefinition Bitcoin.readToken
