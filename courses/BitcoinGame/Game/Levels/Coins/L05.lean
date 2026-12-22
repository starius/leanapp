import Game.Doc.Transactions

World "Coins"
Level 5

Title "Consume exactly once"

Introduction "Now supply a successful authorization. `after` is the result of the same update at height 200 with the final argument set to `true`.

Because the update can fail, the goal looks up `old` with `after.bind fun v => v old`. If the update succeeded, look up `old` in the new view `v`. If it failed, return `none`. The expression `fun v => …` describes what to do with the value `v`.

The second lookup uses `.map Coin.value` to read just the amount inside a found coin. For example, `some original` maps to `some 5000`.

Prove that the old entry disappeared and the new one holds 4,700 sats. Checking the new entry distinguishes a successful spend from an update that failed."

open Bitcoin

Statement : (after.bind fun v => v old) = none ∧ (after.bind fun v => (v fresh).map Coin.value) = some 4700 := by
  Hint (strict := true) "Track the source and destination separately. A missing source alone would also be consistent with a failed update."
  Hint (strict := true) (hidden := true) "Open one goal for each lookup."
  Hint (strict := true) (hidden := true) "Enter `constructor`."
  constructor
  Hint (strict := true) "The first lookup asks for the old outpoint after the spend."
  Hint (strict := true) (hidden := true) "The update removes the old entry. Compute the lookup to check `none`."
  Hint (strict := true) (hidden := true) "Enter `rfl`."
  rfl
  Hint (strict := true) "The second lookup asks for the amount at the new outpoint."
  Hint (strict := true) (hidden := true) "The new coin contains 4,700 sats. Mapping its value keeps the `some` wrapper."
  Hint (strict := true) (hidden := true) "Enter `rfl`."
  rfl

NewDefinition Bitcoin.after
