import Game.Doc.Blocks

World "Connection"
Level 2

Title "A failing suffix"

Introduction "Does the first success survive if a later transaction fails? Apply `firstSpend` twice in sequence. The first pass removes `⟨42, 0⟩` and installs `⟨107, 0⟩`. The second pass would need the old outpoint again.

Verify that the model returns `none` for the **entire** list. The caller cannot use a partial fee total of 300 to justify a block that did not finish connecting."

open Bitcoin

Statement : feesOf [firstSpend, firstSpend] = none := by
  Hint "The view passed to the second update has already lost the original entry."
  Hint (hidden := true) "The first successful step is followed by a failed lookup. Evaluate the whole trace with `decide +kernel`."
  Hint (hidden := true) "Enter `decide +kernel`."
  decide +kernel
