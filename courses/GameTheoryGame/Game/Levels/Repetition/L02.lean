import Game.Metadata

open GT

World "Repetition"
Level 2
Title "One step earlier"

Introduction "Suppose both firms will defect tomorrow after every history. Show that adding the same continuation payoff to both options leaves today’s strict incentive unchanged."

Statement (b : Bool) (future : ℕ) : stageScore false b + future < stageScore true b + future := by
  Hint "Split on `b`, simplify with `simp [stageScore, dilemma]` and use `omega` if arithmetic remains."
  cases b <;> simp [stageScore, dilemma] <;> omega
