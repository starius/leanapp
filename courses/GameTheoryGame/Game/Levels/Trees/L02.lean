import Game.Metadata

open GT

World "Trees"
Level 2
Title "Commitment removes the advantage"

Introduction "Suppose the column player must commit to a single face `c` before seeing the row player’s choice. The claim `∃ c, ∀ r, r ≠ c` would mean one fixed face can defeat every possible row choice.

The symbol `¬` negates the entire claim. Prove that no such fixed face exists. Compare the order of choices with the previous level, where a function could respond differently to each observation."

Statement : ¬ ∃ c : Bool, ∀ r : Bool, r ≠ c := by
  Hint "To disprove a claim, assume it holds and look for a contradiction."
  Hint (hidden := true) "A negation means the assumed claim would imply `False`. Introduce the proposed guarantee."
  Hint (hidden := true) "Try `intro h`."
  intro h
  Hint "What face did the column player promise to use?"
  Hint (hidden := true) "Unpack the existence claim into a fixed choice and a proof of success against every row."
  Hint (hidden := true) "Try `rcases {h} with ⟨c, wins⟩`."
  rcases h with ⟨c, wins⟩
  Hint "Can the row player choose a face that makes the guarantee impossible?"
  Hint (hidden := true) "Applying `{wins}` to `{c}` says that this face differs from itself. Give it `rfl`, the proof of equality, to obtain a contradiction."
  Hint (hidden := true) "Try `exact {wins} {c} rfl`."
  exact wins c rfl
