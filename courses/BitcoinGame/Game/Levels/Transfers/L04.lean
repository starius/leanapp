import Game.Doc.Transactions

World "Transfers"
Level 4

Title "Every output counts"

Introduction "Bitcoin’s amount limit `maxMoney` is 21 million bitcoins expressed in satoshis, or `2,100,000,000,000,000` sats. The sum of the output amounts must fit this limit too.

Imagine a smaller limit of 10. Two outputs worth 6 and 5 each fit, yet their total is 11. Find such a pair for the actual limit. This explains why a node must check the running total even after checking every output.

`Nat` means a nonnegative whole number. In `∃ a b : Nat`, supply two values and then a proof. The three comparisons joined by `∧` can be checked together with `by decide` once the numbers are fixed. The word `by` starts a proof by tactics inside an expression, so inside the brackets `by decide` is a small proof written with the tactic `decide`."

open Bitcoin

Statement : ∃ a b : Nat, a ≤ maxMoney ∧ b ≤ maxMoney ∧ maxMoney < a + b := by
  Hint "Let one output use the entire allowance. How little does the other need to add?"
  Hint (hidden := true) "Try `maxMoney` and 1. Put the values and the proof of all three comparisons inside `⟨…⟩`."
  Hint (hidden := true) "Enter `exact ⟨maxMoney, 1, by decide⟩`."
  exact ⟨maxMoney, 1, by decide⟩

NewTactic decide

NewDefinition Bitcoin.maxMoney
