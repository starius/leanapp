import Game.Metadata

open GT

World "Coalitions"
Level 1
Title "Which splits survive?"

Introduction "Partners A and B earn ten together. Working alone, A can earn two and B can earn four. These fallback payoffs are called their outside options. With transferable utility they may split the ten into any rational shares.

A division is in the core if it distributes the whole value and no coalition can obtain more for itself. Here the only smaller coalitions are the two individuals. Thus `corePair x y` means `x + y = 10 ∧ 2 ≤ x ∧ 4 ≤ y`.

Give A the share `x` and B the remainder `10 - x`. Prove an exact description of which shares work. The symbol `↔` asks for both directions. A core share lies in the interval from two to six, and every share in the interval gives a core division."

/-- For shares `x` and `y`, `corePair x y` means `x + y = 10 ∧ 2 ≤ x ∧ 4 ≤ y`. The full surplus is distributed and each partner receives at least what they could earn alone. -/
DefinitionDoc GT.corePair as "corePair" insert "corePair"

Statement (x : ℚ) : corePair x (10-x) ↔ 2 ≤ x ∧ x ≤ 6 := by
  Hint "What does it take to keep each partner from leaving?"
  Hint (hidden := true) "Expand the core condition to see total value and both minimum payments."
  Hint (hidden := true) "Try `unfold corePair`."
  unfold corePair
  Hint "An interval description must be necessary and sufficient."
  Hint (hidden := true) "Split the equivalence into its forward and reverse implications."
  Hint (hidden := true) "Try `constructor`."
  constructor
  Hint "First assume the division belongs to the core."
  Hint (hidden := true) "Introduce the three conditions as one nested conjunction."
  Hint (hidden := true) "Try `intro h`."
  intro h
  Hint "The first partner needs at least two. The second partner’s minimum limits how much the first can take."
  Hint (hidden := true) "Prove the lower and upper bounds separately."
  Hint (hidden := true) "Try `constructor`."
  constructor
  Hint "Which core condition gives A’s own outside option?"
  Hint (hidden := true) "In `{h}` the total is `.1`. The pair of minimum payments is `.2`, so its first part is `{h}.2.1`."
  Hint (hidden := true) "Try `exact {h}.2.1`."
  exact h.2.1
  Hint "B needs at least four from the remainder. How much is left for A at most?"
  Hint (hidden := true) "The last condition `{h}.2.2` is `4 ≤ 10 - x`. Rearrange it with linear arithmetic."
  Hint (hidden := true) "Try `linarith [{h}.2.2]`."
  linarith [h.2.2]
  Hint "Conversely, suppose A’s share lies in the stated interval."
  Hint (hidden := true) "Introduce the interval bounds."
  Hint (hidden := true) "Try `intro h`."
  intro h
  Hint "First check that the partners distribute exactly the total value."
  Hint (hidden := true) "Separate the budget equation from the minimum payments."
  Hint (hidden := true) "Try `constructor`."
  constructor
  Hint "A receives `x` and B receives everything else."
  Hint (hidden := true) "Add the shares and simplify the linear identity."
  Hint (hidden := true) "Try `linarith`."
  linarith
  Hint "Now neither individual may do better by leaving."
  Hint (hidden := true) "Separate their two outside options."
  Hint (hidden := true) "Try `constructor`."
  constructor
  Hint "The interval starts at A’s outside option."
  Hint (hidden := true) "Use the lower bound in `{h}` directly."
  Hint (hidden := true) "Try `exact {h}.1`."
  exact h.1
  Hint "The upper bound on A leaves B enough to stay."
  Hint (hidden := true) "Subtract the upper bound `{h}.2` from ten."
  Hint (hidden := true) "Try `linarith [{h}.2]`."
  linarith [h.2]

NewDefinition GT.corePair
