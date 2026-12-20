import Game.Doc.Transactions

World "Coins"
Level 6

Title "Try the same input again"

Introduction "One block later, consider another transaction naming the **same** source `old`. Its proposed destination `⟨108, 0⟩` is unused and the supplied authorization is true.

The expression `after.bind fun v => move v …` passes the result of the first spend to the next update. It cannot silently start over from `before`.

Show that this second attempt returns `none`. This is a different check from looking for repeated inputs inside a single transaction."

open Bitcoin

Statement : (after.bind fun v => move v 201 old ⟨108, 0⟩ paying true) = none := by
  Hint "Start with the view after the first payment. Which entry does the second payment need?"
  Hint (hidden := true) "The source lookup fails before the destination or the supplied authorization can help. Compute the update."
  Hint (hidden := true) "Enter `rfl`."
  rfl

Conclusion "So far an argument supplied permission to spend. Where does that verdict come from? Next you will read the programs carried by an input and the output it spends."
