import Game.Play

open GT

World "InfiniteGames"
Level 1
Title "A first-move win"

Introduction "A run `x : Run` is a function `ℕ → ℕ`. Its input is a position starting at zero and its output is the number played. So `x 0` is I’s first move, `x 1` is II’s first move and `x 2` is I’s next move.

A strategy `plan : List ℕ → ℕ` takes a finite list of past moves and returns the next number. The list `history x n` contains exactly the first `n` moves, excluding position `n` itself. A strategy cannot see the future.

In `follows false plan x`, the flag `false` selects I. For every turn number `n`, the move at position `2*n` must equal the plan applied to the history there. Find a plan that forces `x 0 = 7` for every run following it, whatever II does."

/-- A run `x : Run` is a function `ℕ → ℕ`. Its argument is a position starting at zero and `x n` is the move there. -/
DefinitionDoc GT.Run as "Run" insert "Run"

/-- The list `history x n` contains the moves at positions `0` through `n - 1` in order. For position zero it is empty. The move at position `n` is excluded. -/
DefinitionDoc GT.history as "history" insert "history"

/-- In `follows second plan x`, use `false` for I at positions `2*n` and `true` for II at positions `2*n + 1`. At each such position the move must be what the plan prescribes for the preceding history. -/
DefinitionDoc GT.follows as "follows" insert "follows"

Statement : ∃ plan, ∀ x, follows false plan x → x 0 = 7 := by
  Hint "The winning condition concerns only the opening. Is it necessary to read any history?"
  Hint (hidden := true) "A constant strategy is enough. In `fun _ => …` the underscore ignores the input list."
  Hint (hidden := true) "Try `refine ⟨fun _ => 7, ?_⟩`."
  refine ⟨fun _ => 7, ?_⟩
  Hint "The same plan must succeed against every possible sequence of replies."
  Hint (hidden := true) "Introduce a run without restricting the opponent’s numbers."
  Hint (hidden := true) "Try `intro x`."
  intro x
  Hint "Which assumption connects the run to I’s chosen strategy?"
  Hint (hidden := true) "Assume that this run follows the plan on all of I’s turns."
  Hint (hidden := true) "Try `intro h`."
  intro h
  Hint "At which turn number does I play at position zero?"
  Hint (hidden := true) "Apply the guarantee `{h}` at turn zero. Both `2 * 0` and the constant plan compute directly."
  Hint (hidden := true) "Try `exact {h} 0`."
  exact h 0

NewDefinition GT.Run GT.history GT.follows
