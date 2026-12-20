import Game.Doc.Script

World "Spending"
Level 2

Title "A script inside a script"

Introduction "**Pay to Script Hash** (P2SH, BIP16) lets an output identify a program by its hash. The spender reveals that program, called the **redeem script**, along with the arguments it needs.

For an active P2SH spend, `scriptHashGates pushOnly hashMatches innerAccepted` combines three supplied results. The unlocking script may only push data. The revealed script must hash to the expected value. The required inner checks must succeed.

Imagine revealing exactly the promised script but supplying a wrong argument. Show what happens when only the last result is `false`. This model assumes the three results were computed elsewhere."

open Bitcoin

Statement : scriptHashGates true true false = false := by
  Hint "A correct hash identifies the program. It says nothing about whether the arguments make it succeed."
  Hint (hidden := true) "The three Boolean tests must all pass. Compute their result when the third is false."
  Hint (hidden := true) "Enter `rfl`."
  rfl

NewDefinition Bitcoin.scriptHashGates
