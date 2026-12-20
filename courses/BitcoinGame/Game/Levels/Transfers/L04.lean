import Game.Doc.Transactions

World "Transfers"
Level 4

Title "Every output counts"

Introduction "The sum of all outputs must stay within the money range. Prove that two individually permitted values can exceed the limit together."

open Bitcoin

Statement : ∃ a b : Nat, a ≤ maxMoney ∧ b ≤ maxMoney ∧ maxMoney < a + b := by
  Hint "Use `decide` to check the concrete inequalities."
  exact ⟨maxMoney, 1, by decide⟩

NewTactic decide

NewDefinition Bitcoin.maxMoney
