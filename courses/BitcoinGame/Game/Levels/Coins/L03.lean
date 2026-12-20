import Game.Doc.Transactions

World "Coins"
Level 3

Title "Conservation"

Introduction "If total inputs cover total outputs, all input value is accounted for. Why is the premise needed for subtraction on natural numbers?"

open Bitcoin

Statement (available sent : Nat) (cover : sent ≤ available) : sent + fee available sent = available := by
  Hint "Use `unfold fee` before applying arithmetic reasoning."
  unfold fee
  omega

NewTactic unfold
