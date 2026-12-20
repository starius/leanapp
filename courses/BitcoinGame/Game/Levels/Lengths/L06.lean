import Game.Doc.Wire

World "Lengths"
Level 6

Title "A unique count"

Introduction "Could two different counts have the same encoding? Try decoding the same bytes twice. A reader has only one result, so the decoded numbers will have to agree.

Here `same` says that `compact a` and `compact b` are equal. Append the same `tail` to each. The round-trip rule `read_compact n tail` proves `readCount (compact n ++ tail) = some (n, tail)`.

Your goal is `a = b`. First record a read using `have name := proof`. Then use `rw [rule] at name` to replace equals inside that fact. Finally compare the contents of the two successful results."

open Bitcoin

Statement (a b : UInt64) (tail : Bytes) (same : compact a = compact b) : a = b := by
  Hint (strict := true) "Start from the bytes written for the first count. What does reading them recover?"
  Hint (strict := true) (hidden := true) "Apply `read_compact` to `{a}` and `{tail}`. Keep its result as a new fact named `h`."
  Hint (strict := true) (hidden := true) "Enter `have h := read_compact {a} {tail}`."
  have h := read_compact a tail
  Hint (strict := true) "The left side of `{h}` still contains `compact a`. The hypothesis `same` lets you replace it with `compact b`."
  Hint (strict := true) (hidden := true) "Rewrite inside `{h}`. First change the encoding with `same`, then use `read_compact` to evaluate that read."
  Hint (strict := true) (hidden := true) "Enter `rw [{same}, read_compact] at {h}`."
  rw [same, read_compact] at h
  Hint (strict := true) "The equality `{h}` now compares two successful reads with the same suffix. Their numbers must agree."
  Hint (strict := true) (hidden := true) "Use `cases` on the equality to identify the pair components. The notation `<;>` applies the next tactic to every resulting goal. Here it leaves just a reflexive equality for `rfl`."
  Hint (strict := true) (hidden := true) "Enter `cases {h} <;> rfl`."
  cases h <;> rfl

Conclusion "This proves that identical encodings imply identical counts. The earlier canonicality rule worked in the other direction, from a successful read back to the exact input bytes."

NewTactic «have» rw cases

NewTheorem Bitcoin.read_compact
