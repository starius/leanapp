import Game.Play

open GT

World "InfiniteGames"
Level 3
Title "One digit decides"

Introduction "A finite prefix of length `n` contains the entries at positions `k < n`. A payoff set is open if every winning run has a finite prefix that already guarantees a win, whatever comes later.

In `openPayoff win`, start with a run `x` satisfying `win x`. Give a length `n`. For every other run `y`, if `∀ k, k < n → y k = x k`, prove `win y`. The length may depend on the original winning run.

Prove openness for the rule “the first number is seven.” Here we are checking how much of a run certifies the outcome. No strategy needs to be chosen."

/-- The condition `openPayoff win` asks, for each winning `x`, for some length `n` such that every `y` agreeing at all positions `k < n` also wins. The length need not be the same for every winning run. -/
DefinitionDoc GT.openPayoff as "openPayoff" insert "openPayoff"

Statement : openPayoff (fun x => x 0 = 7) := by
  Hint "Whose initial segment must certify a win?"
  Hint (hidden := true) "Begin with an arbitrary run."
  Hint (hidden := true) "Try `intro x`."
  intro x
  Hint "Only winning runs are required to have a certificate."
  Hint (hidden := true) "Assume the first number in `{x}` is seven."
  Hint (hidden := true) "Try `intro hx`."
  intro hx
  Hint "What prefix includes position zero and nothing else?"
  Hint (hidden := true) "Give a length of one. Length zero would contain no moves."
  Hint (hidden := true) "Try `refine ⟨1, ?_⟩`."
  refine ⟨1, ?_⟩
  Hint "To test this certificate, allow a different run with any later moves."
  Hint (hidden := true) "Introduce a second run."
  Hint (hidden := true) "Try `intro y`."
  intro y
  Hint "Which entries of the new run must match the original?"
  Hint (hidden := true) "Assume agreement at every index strictly below the chosen length."
  Hint (hidden := true) "Try `intro agree`."
  intro agree
  Hint "The deciding entry is at index zero. How can you transfer it between runs?"
  Hint (hidden := true) "Apply `{agree}` at zero with the numerical proof `0 < 1`, then rewrite the new run’s first entry."
  Hint (hidden := true) "Try `rw [{agree} 0 (by decide)]`."
  rw [agree 0 (by decide)]
  Hint "The remaining claim is the fact that made the original run a winner."
  Hint (hidden := true) "Supply its winning condition."
  Hint (hidden := true) "Try `exact {hx}`."
  exact hx

NewDefinition GT.openPayoff
