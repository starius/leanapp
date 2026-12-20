import Game.Doc.Script

World "Tokens"
Level 3

Title "Every step consumes bytes"

Introduction "Suppose a program reader keeps taking one token until it runs out of bytes. Why will a successful step always move it forward, even for an instruction with no attached data?

`op : UInt8` is one unsigned byte. The notation `op :: bs` puts it in front of the list `bs`. For example, `82 :: [83]` is `[82, 83]`. Reading 82 alone would leave the shorter list `[83]`.

Here `token : Instruction` is the parsed opcode and data, and `h` records a successful read. Prove that the remaining list has strictly fewer entries. The rule `fewer` needs only the evidence of a successful read. Lean infers the lists and token from it."

open Bitcoin

Statement (op : UInt8) (bs rest : Bytes) (token : Instruction) (h : readToken op bs = some (token, rest)) : rest.length < (op :: bs).length := by
  Hint "Even a command with no payload consumes its opcode byte."
  Hint (hidden := true) "Apply the progress rule `fewer` directly to the hypothesis that the read succeeded."
  Hint (hidden := true) "Enter `exact fewer {h}`."
  exact fewer h

NewTheorem Bitcoin.fewer

NewDefinition Bitcoin.Instruction
