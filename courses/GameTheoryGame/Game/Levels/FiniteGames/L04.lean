import Game.Levels.FiniteGames.L02
import Game.Levels.FiniteGames.L03

open GT

World "FiniteGames"
Level 4
Title "Every two-move table is determined"

Introduction "Prove determinacy for every two-move Boolean table. The disjunction `firstCan win ∨ secondCan win` means either I has one opening that always wins or II has a reply function that always wins.

Use the two preceding results together. The theorem `losing_reply` finds a loss in any row that does not win everywhere. The theorem `assemble_replies` combines such losses, one per opening, into II’s strategy. The first level already showed that the players cannot both have winning strategies."

Statement (win : Bool → Bool → Bool) : firstCan win ∨ secondCan win := by
  Hint (strict := true) "Does the table contain a row of nothing but wins for I?"
  Hint (strict := true) (hidden := true) "Split on the existence of a winning opening and keep the result as a hypothesis."
  Hint (strict := true) (hidden := true) "Try `by_cases h : firstCan win`."
  by_cases h : firstCan win
  Hint "A winning opening is exactly the first alternative in the goal."
  Hint (hidden := true) "Choose the left side of `∨`."
  Hint (hidden := true) "Try `left`."
  left
  Hint "This branch already gives the first player’s guarantee."
  Hint (hidden := true) "Supply the positive case hypothesis."
  Hint (hidden := true) "Try `exact {h}`."
  exact h
  Hint "If I has no winning opening, which player must we equip with a strategy?"
  Hint (hidden := true) "Choose the second alternative."
  Hint (hidden := true) "Try `right`."
  right
  Hint "We can build a strategy by finding a defeating reply to each opening separately."
  Hint (hidden := true) "Apply the theorem that converts such a family of replies to `secondCan win`."
  Hint (hidden := true) "Try `apply assemble_replies`."
  apply assemble_replies
  Hint "Now inspect one arbitrary row."
  Hint (hidden := true) "Name the opening that selects it."
  Hint (hidden := true) "Try `intro a`."
  intro a
  Hint "What fact about this row guarantees a reply that defeats it?"
  Hint (hidden := true) "Use the theorem that finds a false entry when the row cannot be entirely true."
  Hint (hidden := true) "Try `apply losing_reply`."
  apply losing_reply
  Hint "Suppose this whole row did win for I. What would that say about the original table?"
  Hint (hidden := true) "Assume every reply to `{a}` loses to I and aim for a contradiction."
  Hint (hidden := true) "Try `intro wins`."
  intro wins
  Hint "This opening and its guarantee together constitute a winning strategy for I."
  Hint (hidden := true) "Pair `{a}` with `{wins}` and apply the assumption that no such pair exists."
  Hint (hidden := true) "Try `exact {h} ⟨{a}, {wins}⟩`."
  exact h ⟨a, wins⟩

Conclusion "We inspected just two columns and combined just two replies. This proof needs no general principle for making infinitely many choices. An infinite play raises a new question because no last turn is available to start backward induction."

NewTheorem losing_reply assemble_replies
