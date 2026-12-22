import Game.Levels.Existence.L04

open GT

World "Existence"
Level 5
Title "Two players at a fixed point"

Introduction "Fix a candidate profile `(p,q)`. Against the column player’s `q`, the row player’s pure payoffs are `x,y`. Against the row player’s `p`, the column player’s pure payoffs are `z,w`. The bounds `hp` and `hq` make the probabilities valid. The equations `row` and `col` say that each adjustment leaves its probability unchanged.

Use the proved result `fixedBest p x y hp row`. It says that at such a fixed point neither row action improves on the current return, giving `x ≤ blend p x y ∧ y ≤ blend p x y`. Its proof uses cancellation of weighted signed gains and the positive normalizing total. The same result applies to the column player with different inputs.

Show that neither player can gain even with a mixed deviation. The two halves of the goal let each player separately try any valid replacement probability, holding the opponent fixed."

Statement (p q x y z w : ℝ) (hp : 0 ≤ p ∧ p ≤ 1) (hq : 0 ≤ q ∧ q ≤ 1)
    (row : adjust p x y = p) (col : adjust q z w = q) :
    (∀ a, 0 ≤ a ∧ a ≤ 1 → blend a x y ≤ blend p x y) ∧
    (∀ b, 0 ≤ b ∧ b ≤ 1 → blend b z w ≤ blend q z w) := by
  Hint (strict := true) "First ask what the unchanged adjustment says about the two pure row actions."
  Hint (strict := true) (hidden := true) "Give `fixedBest` the row probability, both returns, its probability bounds and its fixed-point equation, in that order."
  Hint (strict := true) (hidden := true) "Try `have rowPure := fixedBest p x y hp row`."
  have rowPure := fixedBest p x y hp row
  Hint "A Nash equilibrium requires both players to be best responding."
  Hint (hidden := true) "Separate the row player’s deviations from the column player’s."
  Hint (hidden := true) "Try `constructor`."
  constructor
  Hint (strict := true) "Keep the column strategy fixed at `q`, so the row payoffs stay `x,y`."
  Hint (strict := true) (hidden := true) "Name an alternative first-action probability."
  Hint (strict := true) (hidden := true) "Try `intro a`."
  intro a
  Hint (strict := true) "Which numbers count as alternative probabilities?"
  Hint (strict := true) (hidden := true) "Introduce the two bounds on `{a}` as a single conjunction."
  Hint (strict := true) (hidden := true) "Try `intro ha`."
  intro ha
  Hint (strict := true) "How can you extend the row player’s two pure bounds to the proposed mixture?"
  Hint (strict := true) (hidden := true) "Use `mixed_bound` with weight `{a}`. Lean can infer the common bound from the goal at `_`. The projections `{rowPure}.1` and `{rowPure}.2` supply the two pure bounds."
  Hint (strict := true) (hidden := true) "Try `exact mixed_bound {a} x y _ {ha} {rowPure}.1 {rowPure}.2`."
  exact mixed_bound a x y _ ha rowPure.1 rowPure.2
  Hint (strict := true) "The column player now considers deviating while the row probability stays `p`."
  Hint (strict := true) (hidden := true) "Choose an arbitrary alternative probability for the column player."
  Hint (strict := true) (hidden := true) "Try `intro b`."
  intro b
  Hint (strict := true) "Only a probability in the unit interval describes a strategy."
  Hint (strict := true) (hidden := true) "Introduce the bounds on `{b}`."
  Hint (strict := true) (hidden := true) "Try `intro hb`."
  intro hb
  Hint (strict := true) "Which fixed-point equation gives the column player’s two pure bounds?"
  Hint (strict := true) (hidden := true) "Use `fixedBest` with probability `q`, returns `z,w` and the evidence `hq` and `col`."
  Hint (strict := true) (hidden := true) "Try `have h := fixedBest q z w hq col`."
  have h := fixedBest q z w hq col
  Hint (strict := true) "The column player also cannot benefit by averaging two bounded returns."
  Hint (strict := true) (hidden := true) "Apply `mixed_bound` to `{b}` with its bounds and both projections of `{h}`."
  Hint (strict := true) (hidden := true) "Try `exact mixed_bound {b} z w _ {hb} {h}.1 {h}.2`."
  exact mixed_bound b z w _ hb h.1 h.2

Conclusion "We proved that any fixed point of this two-action adjustment gives a Nash equilibrium. To prove existence one must also show the full update is continuous and apply a fixed-point theorem. For finite games more generally, the square is replaced by a product of probability simplices."

NewTheorem GT.fixedBest mixed_bound
