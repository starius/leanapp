import Game.Doc.Chain

World "Evidence"
Level 4

Title "All budgets, both directions"

Introduction "Two ways to state a rule should agree on every input. The executable `checkBudget b` rejects excessive weight, then excessive operation cost, then excessive fees. If all three pass, it checks the claim. The proposition `Within b` simply joins the four required upper bounds.

The symbol `↔` means **if and only if**. Prove both that acceptance implies all four bounds and that meeting all four bounds implies acceptance.

For a single limit the pattern is familiar. Rejecting whenever `limit < value` leaves precisely `value ≤ limit`. Start by exposing the two definitions so that Lean can compare all four conditions."

open Bitcoin

Statement (b : Budget) : checkBudget b = true ↔ Within b := by
  Hint (strict := true) "The left side describes a sequence of early exits. The right side states the conditions for getting through them."
  Hint (strict := true) (hidden := true) "Use `unfold` with both names to reveal the Boolean test and the four mathematical bounds."
  Hint (strict := true) (hidden := true) "Enter `unfold checkBudget Within`."
  unfold checkBudget Within
  Hint (strict := true) "For the result to be true, every branch returning false must be avoided. Each avoided branch gives one upper bound."
  Hint (strict := true) (hidden := true) "Lean’s simplifier knows how to reduce Boolean decisions, conditionals and negated strict inequalities. Try it without extra rules."
  Hint (strict := true) (hidden := true) "Enter `simp`."
  simp

Conclusion "You proved an equivalence for every set of block measurements in this model. It covers the four stated limits. It assumes the measurements are correct and leaves transaction parsing, spend validation and the other consensus rules outside the theorem.

You can now follow a payment from its first byte to a candidate chain, and say what evidence each step requires. These exercises do not certify a node or any real payment."
