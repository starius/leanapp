import Game.Metadata

open GT

World "Mixing"
Level 4
Title "The fair pair is Nash"

Introduction "Maximizing column utility means minimizing row utility. Check both unilateral inequalities for arbitrary alternative coins. The equalities here hold even without bounds on `p` and `q`."

Statement (p q : ℚ) : pennies p (1/2) ≤ pennies (1/2) (1/2) ∧
    pennies (1/2) (1/2) ≤ pennies (1/2) q := by
  Hint "Expand both lotteries. Each side simplifies to zero, so `linarith` can compare them."
  unfold pennies lottery
  constructor <;> linarith
