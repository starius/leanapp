import Game.Metadata

open GT

World "Potential"
Level 4
Title "A neutral mutant"

Introduction "A resident action can be a best response to itself without being evolutionarily stable. Suppose resident and mutant tie against residents. An evolutionary stability test then requires the resident to beat the mutant against mutants. Refute that extra test when every encounter pays the same."

def GT.resistsPure (u : Bool → Bool → ℚ) (r : Bool) : Prop :=
  ∀ m, m ≠ r → u m r < u r r ∨ (u m r = u r r ∧ u m m < u r m)

def GT.neutralGame (u : ℚ) (_ _ : Bool) : ℚ := u

/-- A resident must beat each distinct pure mutant against residents or, after a tie against residents, earn more than the mutant against mutants. -/
DefinitionDoc GT.resistsPure as "resistsPure" insert "resistsPure"

/-- In this symmetric game all encounters pay the same amount to each player, regardless of their actions. -/
DefinitionDoc GT.neutralGame as "neutralGame" insert "neutralGame"

Statement (u : ℚ) : (∀ a, neutralGame u a false ≤ neutralGame u false false) ∧
    ¬ resistsPure (neutralGame u) false := by
  Hint "Check the Nash inequality for each action. Then assume resistance and test the distinct mutant `true`. Simplify its strict comparisons with `simp [neutralGame]`."
  constructor
  · intro a
    simp [neutralGame]
  · intro h
    have bad := h true (by decide)
    simp [neutralGame] at bad

NewDefinition GT.resistsPure GT.neutralGame
