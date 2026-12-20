import Game.Play

open GT

World "InfiniteGames"
Level 1
Title "A first-move win"

Introduction "Player I wins exactly when the first digit is `7`. Give a strategy for I and verify it for every compatible run, regardless of later moves."

/-- An infinite play is a function from positions to natural numbers. The first move is `x 0`. -/
DefinitionDoc GT.Run as "Run" insert "Run"

/-- The list `history x n` contains the first `n` moves of run `x`, before position `n`. -/
DefinitionDoc GT.history as "history" insert "history"

/-- A run follows a strategy when every move of the specified player agrees with its prescription on the preceding history. Use `false` for I and `true` for II. -/
DefinitionDoc GT.follows as "follows" insert "follows"

Statement : ∃ plan, ∀ x, follows false plan x → x 0 = 7 := by
  Hint "A constant plan suffices. If `h` says the run follows it, then `h 0` describes its first move."
  refine ⟨fun _ => 7, ?_⟩
  intro x h
  exact h 0

NewDefinition GT.Run GT.history GT.follows
