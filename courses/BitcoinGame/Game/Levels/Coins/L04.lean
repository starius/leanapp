import Game.Doc.Transactions

World "Coins"
Level 4

Title "A failed authorization"

Introduction "A valid spend changes the view. The model `move view height src dst out authorized` handles one input and one output.

- Find the source in `view`. Require a distinct, unused destination.
- At `height`, require both maturity and permission to spend.
- Check the amounts. Remove the source and add `out` at the destination.

Success gives `some newView`. A failed check gives `none`. Here `before` holds `original` at `old`, the outpoint `⟨42, 0⟩`. The new outpoint `fresh` is `⟨107, 0⟩` and `paying` is the 4,700-sat output.

At height 200 the coin is mature. Set the supplied authorization verdict to `false` and prove that no updated view is returned."

open Bitcoin

Statement : move before 200 old fresh paying false = none := by
  Hint "Which argument represents permission to spend? The coin’s age cannot supply that permission."
  Hint (hidden := true) "The final argument is `false`, so the authorization check stops the update. Evaluate the result."
  Hint (hidden := true) "Enter `rfl`."
  rfl

NewDefinition Bitcoin.move Bitcoin.before Bitcoin.old Bitcoin.fresh Bitcoin.paying
