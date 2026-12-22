import Game.Doc.Wire

World "Lengths"
Level 1

Title "The last single byte"

Introduction "The function `compact n` writes the count `n` as CompactSize bytes. Values up to 252 stand alone. For example, `compact 7 = [7]`. The last three possible byte values, 253 through 255, are reserved as markers.

The symbol `∃` means *there exists*. A `UInt64` is an unsigned integer stored in 64 bits. Find a count of this type whose encoding is exactly `[252]`.

To prove an existence claim in Lean, give an example value and show that it works. Logicians call this value a witness. In this course we say *example* to avoid confusion with Bitcoin’s witness data, which you will meet soon. For the analogous goal with `[7]`, one could write `exact ⟨7, rfl⟩`. The angled brackets package the value and the proof together."

open Bitcoin

Statement : ∃ n : UInt64, compact n = [252] := by
  Hint "Does 252 stand for itself, or does it introduce more bytes?"
  Hint (hidden := true) "Choose 252 as the example. The remaining equality is a direct computation."
  Hint (hidden := true) "Enter `exact ⟨252, rfl⟩`."
  exact ⟨252, rfl⟩

NewDefinition Bitcoin.compact
