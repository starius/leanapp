import Game.Metadata

open GT

World "Potential"
Level 4
Title "A neutral mutant"

Introduction "In a symmetric population game, `u a b` is the payoff to action `a` against action `b`. Most individuals use a resident action `r`. A few newcomers use a distinct mutant action `m`. Higher payoffs are better again.

A best reply to the resident may merely tie it. The stronger test `resistsPure u r` asks, for every distinct pure mutant, whether one of two things happens.

* Against residents the resident earns strictly more than the mutant.
* They tie against residents, but against mutants the resident earns strictly more than the mutant.

This is the condition for an evolutionarily stable strategy (ESS), introduced by Maynard Smith and Price, here checked only against pure mutants.

In `neutralGame u` every encounter pays the same number `u`. Prove that `false` is a best response to itself but fails this resistance test. A tie in every encounter is exactly what makes the second part fail."

def GT.resistsPure (u : Bool → Bool → ℚ) (r : Bool) : Prop :=
  ∀ m, m ≠ r → u m r < u r r ∨ (u m r = u r r ∧ u m m < u r m)

def GT.neutralGame (u : ℚ) (_ _ : Bool) : ℚ := u

/-- For each `m ≠ r`, compare payoffs against residents. Require `u m r < u r r`, or a tie and then `u m m < u r m` against mutants. This test considers pure mutant actions. -/
DefinitionDoc GT.resistsPure as "resistsPure" insert "resistsPure"

/-- In `neutralGame u a b`, every action `a` against every opponent `b` yields the same rational payoff `u`. -/
DefinitionDoc GT.neutralGame as "neutralGame" insert "neutralGame"

Statement (u : ℚ) : (∀ a, neutralGame u a false ≤ neutralGame u false false) ∧
    ¬ resistsPure (neutralGame u) false := by
  Hint "Do the best-response and resistance tests treat ties alike?"
  Hint (hidden := true) "Split the weak Nash comparison from the failure of resistance."
  Hint (hidden := true) "Try `constructor`."
  constructor
  Hint "What could a different action earn against a resident in a neutral game?"
  Hint (hidden := true) "Name any alternative to the resident action."
  Hint (hidden := true) "Try `intro a`."
  intro a
  Hint "Both actions earn the constant payoff."
  Hint (hidden := true) "Expand the neutral payoff and check the weak comparison."
  Hint (hidden := true) "Try `simp [neutralGame]`."
  simp [neutralGame]
  Hint "To refute resistance, imagine it holds and test a distinct mutant."
  Hint (hidden := true) "Introduce the proposed evidence of resistance."
  Hint (hidden := true) "Try `intro h`."
  intro h
  Hint (strict := true) "Which action differs from the resident `false`?"
  Hint (strict := true) (hidden := true) "Apply `{h}` to `true`. The short proof `by decide` confirms that the two actions differ."
  Hint (strict := true) (hidden := true) "Try `have bad := {h} true (by decide)`."
  have bad := h true (by decide)
  Hint "Neither strict advantage is possible when every payoff is `u`."
  Hint (hidden := true) "Simplify both branches of the resistance claim in `{bad}` to obtain a contradiction."
  Hint (hidden := true) "Try `simp [neutralGame] at {bad}`."
  simp [neutralGame] at bad

Conclusion "When both players use the resident action, neither can gain by switching. That makes the pair a symmetric Nash equilibrium. But a distinct pure mutant ties the resident against both kinds of opponent, so the resident is not evolutionarily stable."

NewDefinition GT.resistsPure GT.neutralGame
