import Game.Doc.Transactions

World "Transfers"
Level 1

Title "Which output?"

Introduction "One transaction can create several outputs. To spend a particular one, give both the transaction ID and the output’s position, starting at zero. The pair is called an **outpoint**. In a transaction with three outputs the positions are 0, 1 and 2.

`⟨42, 1⟩` would mean the second output of transaction 42. Real IDs are 32 bytes long. We use small invented IDs so you can follow the references.

The example `payment` has one input spending the **first** output of transaction 42. `prevouts tx` lists the outpoints named by the inputs of `tx`. Find the missing index `k` in the goal. It is a `UInt32`, an unsigned 32-bit integer."

open Bitcoin

Statement : ∃ k : UInt32, prevouts payment = [⟨42, k⟩] := by
  Hint "Start counting at zero. Which index names the first output?"
  Hint (hidden := true) "Supply the index as the witness for `∃`. The one-element list can then be checked with `rfl`."
  Hint (hidden := true) "Enter `exact ⟨0, rfl⟩`."
  exact ⟨0, rfl⟩

NewDefinition Bitcoin.payment Bitcoin.prevouts Bitcoin.Outpoint
