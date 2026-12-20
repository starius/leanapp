import Game.Metadata

open GT

World "Minimax"
Level 3
Title "A finite minimax certificate"

Introduction "A saddle point combines two guarantees. The statement `fairSaddle p q v` first requires valid probabilities `p` and `q`. Then it asks that every column mixture against `p` give the row player at least `v`, and every row mixture against `q` give the row player at most `v`.

Find such a pair for value zero. The opposing probabilities range over the full rational interval from zero to one, including the endpoints. You need a reason that works for all of them."

/-- The certificate `fairSaddle p q v` consists of `prob p`, `prob q`, a floor `v ≤ pennies p b` for every valid `b` and a ceiling `pennies a q ≤ v` for every valid `a`. -/
DefinitionDoc GT.fairSaddle as "fairSaddle" insert "fairSaddle"

Statement : ∃ p q, fairSaddle p q 0 := by
  Hint (strict := true) "A fair row coin gave the lower bound. Which column coin should give the matching upper bound?"
  Hint (strict := true) (hidden := true) "Both players can use the same probability. Prove once that one half is valid and keep that fact with `have`."
  Hint (strict := true) (hidden := true) "Try `have fair : prob (1/2) := by norm_num [prob]`."
  have fair : prob (1/2) := by norm_num [prob]
  Hint "Supply the two probabilities and their validity proofs. What remains to establish the value?"
  Hint (hidden := true) "The first four entries are the row coin, the column coin and the two copies of `{fair}`. Leave one goal for each guarantee."
  Hint (hidden := true) "Try `refine ⟨1/2, 1/2, {fair}, {fair}, ?_, ?_⟩`."
  refine ⟨1/2, 1/2, fair, fair, ?_, ?_⟩
  Hint "Defend the row player’s floor against an arbitrary column choice."
  Hint (hidden := true) "Introduce the column probability first."
  Hint (hidden := true) "Try `intro b`."
  intro b
  Hint "The opponent is allowed every legal probability."
  Hint (hidden := true) "Assume `prob {b}`."
  Hint (hidden := true) "Try `intro hb`."
  intro hb
  Hint "Compute the effect of holding the row coin fair."
  Hint (hidden := true) "Expose the nested weighted averages."
  Hint (hidden := true) "Try `unfold pennies lottery`."
  unfold pennies lottery
  Hint "The row payoff is always zero against this fair row choice."
  Hint (hidden := true) "Combine the opposite terms to prove the lower bound."
  Hint (hidden := true) "Try `linarith`."
  linarith
  Hint "Now defend the column player’s ceiling against an arbitrary row choice."
  Hint (hidden := true) "Introduce the row probability."
  Hint (hidden := true) "Try `intro a`."
  intro a
  Hint "The row probability is assumed valid."
  Hint (hidden := true) "Name this premise."
  Hint (hidden := true) "Try `intro ha`."
  intro ha
  Hint "This time the column coin is fixed at one half."
  Hint (hidden := true) "Expand both expected-value definitions."
  Hint (hidden := true) "Try `unfold pennies lottery`."
  unfold pennies lottery
  Hint "The row player cannot get a positive expected payoff."
  Hint (hidden := true) "Cancel the opposite terms to verify the upper bound."
  Hint (hidden := true) "Try `linarith`."
  linarith

NewDefinition GT.fairSaddle
