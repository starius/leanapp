import Game.Metadata

open GT

World "Lotteries"
Level 5
Title "Same marginals, different law"

Introduction "A common coin recommends matching actions. Both players see each action half the time, and the first pair occurs with probability `1/2`. Show that independent fair coins cannot reproduce that probability."

Statement : (1/2 : ℚ) ≠ (1/2) * (1/2) := by
  Hint "An independent pair has probability `1/4`. Use `norm_num`."
  norm_num
