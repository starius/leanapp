import Game.Play

open GT

World "FiniteGames"
Level 1
Title "Incompatible winning plans"

Introduction "Read `win : Bool → Bool → Bool` as a table with an opening for the row, a reply for the column and a Boolean result. A winning opening for I must give `true` in both columns.

* `firstCan win` means `∃ a, ∀ b, win a b = true`. One opening works against every reply.
* `secondCan win` means `∃ plan, ∀ a, win a (plan a) = false`. One response rule defeats every opening, but its reply may depend on the opening.

Suppose `first` provides a winning opening. Show that II cannot also have a winning plan. What would the table say if these two strategies played against each other?"

/-- There is an opening `a` such that `win a b = true` for every answer `b`. Player I must pick the opening before seeing the reply. -/
DefinitionDoc GT.firstCan as "firstCan" insert "firstCan"

/-- There is a function `plan : Bool → Bool` such that `win a (plan a) = false` for every opening `a`. Player II may base the reply on the opening. -/
DefinitionDoc GT.secondCan as "secondCan" insert "secondCan"

Statement (win : Bool → Bool → Bool) (first : firstCan win) : ¬ secondCan win := by
  Hint "Imagine that both players have guarantees. Can they both hold in their head-to-head match?"
  Hint (hidden := true) "To prove a negation, assume the existence of II’s winning strategy."
  Hint (hidden := true) "Try `intro second`."
  intro second
  Hint (strict := true) "We need to know what I plays in this match."
  Hint (strict := true) (hidden := true) "Unpack `first` into one opening and the evidence that every reply loses to it."
  Hint (strict := true) (hidden := true) "Try `rcases first with ⟨a, wins⟩`."
  rcases first with ⟨a, wins⟩
  Hint (strict := true) "How will II answer that opening?"
  Hint (strict := true) (hidden := true) "Extract the alleged response function and its guarantee from `{second}`."
  Hint (strict := true) (hidden := true) "Try `rcases {second} with ⟨plan, beats⟩`."
  rcases second with ⟨plan, beats⟩
  Hint (strict := true) "Play I’s opening against exactly the reply prescribed by II."
  Hint (strict := true) (hidden := true) "Apply I’s universal guarantee `{wins}` to the reply `{plan} {a}`."
  Hint (strict := true) (hidden := true) "Try `have clash := {wins} ({plan} {a})`."
  have clash := wins (plan a)
  Hint "The second player predicts the opposite outcome for this very pair of moves."
  Hint (hidden := true) "Use II’s guarantee at `{a}` to replace the table entry in `{clash}` by `false`."
  Hint (hidden := true) "Try `rw [{beats} {a}] at {clash}`."
  rw [beats a] at clash
  Hint "Can one Boolean result be both `false` and `true`?"
  Hint (hidden := true) "There is no case of an equality between the two distinct Boolean values. Eliminate that impossible equality."
  Hint (hidden := true) "Try `cases {clash}`."
  cases clash

NewDefinition GT.firstCan GT.secondCan
