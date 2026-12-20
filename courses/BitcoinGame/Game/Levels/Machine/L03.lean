import Game.Doc.Script

World "Machine"
Level 3

Title "Stack underflow"

Introduction "Run the same instruction with just one item. Execution must stop before the following push."

open Bitcoin

Statement : execute [147,85] [[3]] = .error .invalidStackOperation := by
  Hint "A later push cannot supply an earlier operand. Use `decide +kernel`."
  decide +kernel
