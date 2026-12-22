import Game.Doc.Transactions

World "Coins"
Level 2

Title "Where are the fees?"

Introduction "Where did the 300 sats go? A transaction fee is the difference between the value of the old outputs consumed and the value of the new outputs created. A block’s coinbase can collect that difference. There is no separate fee field in the transaction.

`original.value` selects the coin’s amount, 5,000 sats. `outputTotal payment` adds up its new outputs, here just 4,700 sats. Once the inputs cover the outputs, `fee available sent` subtracts the second amount from the first.

Find `f` and prove both that it is the computed fee and that it equals 300. A proof of `∃ f, P f ∧ Q f` can be packaged as `⟨value, proofOfP, proofOfQ⟩`."

open Bitcoin

Statement : ∃ f, fee original.value (outputTotal payment) = f ∧ f = 300 := by
  Hint "Subtract the total sent from the available value. The result is the value to supply."
  Hint (hidden := true) "Use `exact` with 300 followed by two proofs. Both equalities reduce by computation."
  Hint (hidden := true) "Enter `exact ⟨300, rfl, rfl⟩`."
  exact ⟨300, rfl, rfl⟩

NewDefinition Bitcoin.fee Bitcoin.outputTotal
