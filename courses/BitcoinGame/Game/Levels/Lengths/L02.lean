import Game.Doc.Wire

World "Lengths"
Level 2

Title "The first marker"

Introduction "What changes at 253? A leading 253 announces a two-byte payload. The marker is separate from the value. For example, `compact 258` gives `[253, 2, 1]` because `258 = 2 + 1 * 256`.

Encode the count 253. Explain to yourself why 253 appears twice and why the final zero must be present. Then verify the three-byte list."

open Bitcoin

Statement : compact 253 = [253, 253, 0] := by
  Hint "After the marker, two bytes must encode 253 in little-endian order."
  Hint (hidden := true) "There are 253 ones and zero groups of 256. The complete list is now a concrete equality."
  Hint (hidden := true) "Enter `rfl`."
  rfl
