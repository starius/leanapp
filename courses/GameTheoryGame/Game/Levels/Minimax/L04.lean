import Game.Metadata

open GT

World "Minimax"
Level 4
Title "Why the value is unique"

Introduction "Two certificates might use different optimal strategies. Test each row guarantee against the other certificate’s column to show their values must coincide."

Statement (p q r s v w : ℚ) (h : fairSaddle p q v) (k : fairSaddle r s w) : v = w := by
  Hint "Unpack each certificate with `rcases`. Pair bounds on `pennies p s` and on `pennies r q`."
  rcases h with ⟨hp, hq, low, high⟩
  rcases k with ⟨hr, hs, low', high'⟩
  linarith [low s hs, high' p hp, low' q hq, high r hr]

Conclusion "This argument certifies a value when the bounds meet. The general minimax theorem proves that optimal mixed strategies exist for every nonempty finite two-player zero-sum game."

NewTactic rcases
