import Game.Play

open GT

World "FiniteGames"
Level 1
Title "Incompatible winning plans"

Introduction "If one opening always wins, prove that no strategy of the second player defeats every opening."

/-- The first player can choose one action that wins against both replies. -/
DefinitionDoc GT.firstCan as "firstCan" insert "firstCan"

/-- The second player can observe the first move and respond by a function that defeats every opening. -/
DefinitionDoc GT.secondCan as "secondCan" insert "secondCan"

Statement (win : Bool → Bool → Bool) (first : firstCan win) : ¬ secondCan win := by
  Hint "Unpack both claims with `rcases`. Play the winning opening against the alleged counterstrategy and compare their predictions."
  intro second
  rcases first with ⟨a, wins⟩
  rcases second with ⟨plan, beats⟩
  have clash := wins (plan a)
  rw [beats a] at clash
  cases clash

NewDefinition GT.firstCan GT.secondCan
