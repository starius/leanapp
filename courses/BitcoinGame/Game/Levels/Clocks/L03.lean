import Game.Doc.Blocks

World "Clocks"
Level 3

Title "A relative delay"

Introduction "BIP68 uses the sequence number to require a minimum age for an input. In these version-2 examples the rule is active. Bit 31 would disable it. With both bits 31 and 22 clear, the low 16 bits specify a delay in blocks. Bits are numbered from zero at the least significant end.

Read `oldEnough active version sequence birth priorMTP height parentMTP` in order. The first three arguments select the rule. The next two describe when the coin appeared, and the last two describe the candidate block. MTP means median time past. Both MTP arguments are unused zeros here.

For sequence 3, a coin born at height 10 is old enough at 13. Find the first height `h` for a coin born at 200. Prove both success at `h` and failure one block earlier."

open Bitcoin

Statement : ∃ h, oldEnough true 2 3 200 0 h 0 = true ∧ oldEnough true 2 3 200 0 (h-1) 0 = false := by
  Hint "For a relative block delay, reaching the required age is enough. Add the delay to the birth height."
  Hint (hidden := true) "Give 203 as the witness. The two concrete tests at 203 and 202 can share one `by decide` proof."
  Hint (hidden := true) "Enter `exact ⟨203, by decide⟩`."
  exact ⟨203, by decide⟩

NewDefinition Bitcoin.oldEnough
