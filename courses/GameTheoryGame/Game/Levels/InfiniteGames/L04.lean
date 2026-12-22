import Game.Play

open GT

World "InfiniteGames"
Level 4
Title "Eventual success"

Introduction "Now I wins when seven appears at any position. In `∃ n, x n = 7` the witness `n` is the index of one occurrence. It might be very large. No single fixed prefix length catches all possible first occurrences.

Show that the payoff set is still open. After learning where a particular winning run contains seven, give a prefix length that forces every run with that same beginning to contain seven as well. Be careful with the difference between an index and a length. A prefix of length three includes positions zero, one and two."

Statement : openPayoff (fun x => ∃ n, x n = 7) := by
  Hint "The certificate is allowed to depend on the original run."
  Hint (hidden := true) "Introduce that run first."
  Hint (hidden := true) "Try `intro x`."
  intro x
  Hint "We only need a certificate if a seven actually occurs."
  Hint (hidden := true) "Assume the existence of a successful index in `{x}`."
  Hint (hidden := true) "Try `intro hx`."
  intro hx
  Hint (strict := true) "Where does this run contain seven?"
  Hint (strict := true) (hidden := true) "Unpack the winning condition into an index and an equation for that entry."
  Hint (strict := true) (hidden := true) "Try `rcases {hx} with ⟨n, hit⟩`."
  rcases hx with ⟨n, hit⟩
  Hint "How long must the prefix be to include the successful index itself?"
  Hint (hidden := true) "Agreement is required only at indices strictly below the length. Choose one more than `{n}`."
  Hint (hidden := true) "Try `refine ⟨{n}+1, ?_⟩`."
  refine ⟨n+1, ?_⟩
  Hint "Now test every run with that same beginning."
  Hint (hidden := true) "Introduce an arbitrary second run."
  Hint (hidden := true) "Try `intro y`."
  intro y
  Hint "Which evidence lets us transfer the successful entry?"
  Hint (hidden := true) "Assume the two runs agree at every position in the chosen prefix."
  Hint (hidden := true) "Try `intro agree`."
  intro agree
  Hint "A winning index for the second run is already available from the first."
  Hint (hidden := true) "Reuse `{n}` as the witness for the new existential goal."
  Hint (hidden := true) "Try `refine ⟨{n}, ?_⟩`."
  refine ⟨n, ?_⟩
  Hint "Why does the agreement condition apply at this index?"
  Hint (hidden := true) "The tactic `omega` proves linear facts about natural numbers, such as `{n} < {n}+1`. Supply that fact with `(by omega)` and rewrite the new entry."
  Hint (hidden := true) "Try `rw [{agree} {n} (by omega)]`."
  rw [agree n (by omega)]
  Hint "The original run contains seven at precisely this index."
  Hint (hidden := true) "Use the saved equation `{hit}` to finish the certificate."
  Hint (hidden := true) "Try `exact {hit}`."
  exact hit

Conclusion "We proved openness for two examples. The Gale–Stewart theorem (1953) says that games with open payoff sets are determined. Martin’s theorem extends this to Borel sets, built from open sets by complements and countable unions. These results hold in ordinary set theory with the axiom of choice.

The axiom of determinacy goes further. It says that for every subset of all infinite sequences of natural numbers, using that subset as I’s payoff set gives one player a winning strategy. This conflicts with the full axiom of choice. We have used no axiom of determinacy in these examples."
