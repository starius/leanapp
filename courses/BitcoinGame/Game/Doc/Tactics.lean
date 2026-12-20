import GameApi

/-- Use `rfl` when both sides of an equality reduce to the same value. -/
TacticDoc rfl

/-- Use `decide` to check a concrete proposition, such as an inequality between two known amounts. -/
TacticDoc decide

/-- Use `exact h` to give a proof of the goal. A pair such as `⟨3, rfl⟩` supplies a witness and a proof about it. -/
TacticDoc exact

/-- Use `rw [h]` to replace the left side of an equality by its right side. Use `rw [← h]` to go backwards. -/
TacticDoc rw

/-- Use `have h := rule x` to record an intermediate result for the value `x`. -/
TacticDoc «have»

/-- Use `cases h` on an equality between matching constructors to identify their arguments. -/
TacticDoc cases

/-- For a conjunction, `constructor` opens one goal for each part. -/
TacticDoc constructor

/-- Use `omega` to combine linear equations and inequalities on natural numbers or integers. -/
TacticDoc omega

/-- Use `unfold fee` to expose the calculation behind a definition. -/
TacticDoc unfold

/-- Use `intro h` to assume the premise of an implication or introduce an arbitrary input. -/
TacticDoc intro

/-- Use `simp [rule]` to simplify with a definition or equation. Add `at h` to work in a hypothesis. -/
TacticDoc simp

/-- Use `apply rule` to replace the target by the premises of a matching rule. -/
TacticDoc apply
