import GameApi

/-- `rfl` closes an equality when its two sides compute to the same expression. For example, `rfl` proves `1 + 2 = 3`. First predict the result. If the two sides differ, calculation cannot make the claim true. -/
TacticDoc rfl

/-- `decide` checks a proposition with a computable decision procedure, such as `3 < 5`. It can check several concrete comparisons joined by `∧`. For larger Script traces, `decide +kernel` asks Lean’s kernel to perform the reduction. With unknown quantities, look for a general proof instead. -/
TacticDoc decide

/-- `exact h` finishes a goal when `h` proves it. A rule can take arguments, as in `exact little_size 2 x`. To show that something exists, supply a value and its proof. For `∃ n : Nat, n + 1 = 4`, use `exact ⟨3, rfl⟩`. -/
TacticDoc exact

/-- Given `h : a = b`, use `rw [h]` to replace `a` by `b` in the goal, or `rw [← h]` for the reverse. With `rw [h] at k`, only the fact named `k` changes. Rules in a list apply in order. -/
TacticDoc rw

/-- `have h := rule x` adds a fact named `h` while keeping the current goal. For instance, `have h := read_compact 7 []` records what happens when the encoded 7 is read back. -/
TacticDoc «have»

/-- `cases h` reasons by the ways a fact could be built. For an equality like `some (a, tail) = some (b, tail)`, both sides must have equal contents. Splitting this equality identifies the two numbers. -/
TacticDoc cases

/-- For a goal `P ∧ Q`, meaning that both claims hold, `constructor` creates two goals. Prove the first, then the second. The same tactic splits `P ↔ Q` into the two implications. -/
TacticDoc constructor

/-- `omega` proves linear arithmetic on natural numbers and integers from the available hypotheses. For example, `a + b ≤ m` with natural numbers implies `b ≤ m`. Unfold any unfamiliar arithmetic definitions first. -/
TacticDoc omega

/-- `unfold fee` replaces each occurrence of `fee a b` in the goal by its definition `a - b`. You can then use arithmetic reasoning on the result. -/
TacticDoc unfold

/-- For a goal `P → Q`, `intro h` puts the assumption `h : P` in the context and leaves `Q` to prove. For a universal claim it introduces an arbitrary input. -/
TacticDoc intro

/-- `simp [f, rule]` opens the definition `f` and simplifies using the named rule and Lean’s standard simplifications. Write `simp [f] at h` to simplify the hypothesis `h` instead of the goal. -/
TacticDoc simp

/-- `apply rule` matches the conclusion of a rule to the current goal. Its remaining assumptions become new goals. Use `exact` when you already have a complete proof. -/
TacticDoc apply
