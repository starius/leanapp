import Game.Doc.Transactions

World "Transfers"
Level 5

Title "Bound a single output"

Introduction "Now reason in the other direction. Suppose two outputs together are within the limit. Because neither can be negative, neither can be larger than their total. For example, if the amounts are 4 and 6, the second is at most the total 10.

Use the hypothesis `h : a + b ≤ maxMoney` to prove that `b` is within the limit for **all** natural numbers `a` and `b`.

Lean’s `omega` tactic combines linear arithmetic facts about integers and natural numbers. It knows that natural numbers are nonnegative."

open Bitcoin

Statement (a b : Nat) (h : a + b ≤ maxMoney) : b ≤ maxMoney := by
  Hint "Dropping the nonnegative term `a` can only decrease the sum."
  Hint (hidden := true) "The goal follows from `b ≤ a + b` and `h`. Ask Lean’s linear arithmetic tactic to combine them."
  Hint (hidden := true) "Enter `omega`."
  omega

Conclusion "These checks used only the transaction itself. Knowing that the total fits the permitted range still leaves open whether the inputs actually cover it."

NewTactic omega
