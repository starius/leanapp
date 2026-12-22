import Game.Doc.Script

World "Machine"
Level 3

Title "Stack underflow"

Introduction "A command that needs two items cannot run on a stack with only one. The interpreter stops immediately with a **stack underflow** error, called `.invalidStackOperation` here.

Trace the program `[147, 85]` on `[[3]]`. The first instruction is addition. The second would push 5. Prove that the second instruction never gets a chance to supply another number."

open Bitcoin

Statement : execute [147,85] [[3]] = .error .invalidStackOperation := by
  Hint "Think about the stack at the moment 147 runs. Later instructions cannot repair an earlier missing operand."
  Hint (hidden := true) "The expected error is fully specified. No value needs to be supplied. Use the kernel check directly."
  Hint (hidden := true) "Enter `decide +kernel`."
  decide +kernel
