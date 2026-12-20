import Game.Doc.Blocks

World "Connection"
Level 4

Title "Fees move value"

Introduction "The **claim** is the total amount paid out by the coinbase. It may be less than the allowance. At height `h` the rule is `claim ≤ subsidy h + fees`, recorded in the hypothesis `cap`.

Fees transfer existing value. To bound the newly claimed part, subtract fees from the claim. For instance, a claim of 950 with fees of 50 leaves 900. With a claim of 30 and fees of 50, natural-number subtraction stops at zero.

Prove that the remainder never exceeds the subsidy. You may treat `subsidy h` as one unknown nonnegative quantity."

open Bitcoin

Statement (claim fees h : Nat) (cap : claim ≤ subsidy h + fees) : claim - fees ≤ subsidy h := by
  Hint "There is no need to determine the halving interval. The upper bound on the entire claim is already given."
  Hint (hidden := true) "Use linear arithmetic. It handles natural-number subtraction both when fees cover the claim and when they do not."
  Hint (hidden := true) "Enter `omega`."
  omega
