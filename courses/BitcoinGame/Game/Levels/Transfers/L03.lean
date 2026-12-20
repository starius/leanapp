import Game.Doc.Transactions

World "Transfers"
Level 3

Title "One coin counted twice"

Introduction "If a transaction lists two inputs, can it name the same earlier output twice? An output represents one amount. Repeating its name would try to count that amount twice.

`doubled` is a copy of `payment` with the same input repeated. Its outpoint list is `[⟨42, 0⟩, ⟨42, 0⟩]`. A pair like `[⟨42, 0⟩, ⟨42, 1⟩]` would instead name two different outputs.

Verify that `basicChecks doubled` fails. No lookup of older transactions or verification of signatures is needed for this check."

open Bitcoin

Statement : basicChecks doubled = false := by
  Hint "Compare the entire outpoints. The IDs and the indices both agree."
  Hint (hidden := true) "The rule requiring distinct entries can be evaluated on this concrete list."
  Hint (hidden := true) "Enter `rfl`."
  rfl

NewDefinition Bitcoin.doubled
