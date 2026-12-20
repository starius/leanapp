import Game.Metadata

open GT

World "Trees"
Level 3
Title "Start at the last decision"

Introduction "A new firm chooses whether to enter a market. An incumbent is the firm already there. If entry occurs, the incumbent can accommodate the newcomer or fight by starting a price war. In `entry enter fight`, the first Boolean is `true` for entry and the second is `true` for fighting.

| Outcome | Entrant, incumbent |
|---|---|
| Stay out | `(1, 3)` |
| Enter, accommodate | `(2, 2)` |
| Enter, fight | `(0, 0)` |

Start backward induction at the last decision. The goal `∃ fight, colBest entry true fight` asks for the incumbent’s best action after entry. Compare the second payoffs, since the incumbent is the column player."

/-- Staying out pays `(1,3)`. Entry followed by accommodation pays `(2,2)` and entry followed by a fight pays `(0,0)`. -/
DefinitionDoc GT.entry as "entry" insert "entry"

Statement : ∃ fight, colBest entry true fight := by
  Hint "Once the entrant is in, which two outcomes can the incumbent still choose between?"
  Hint (hidden := true) "Accommodation pays the incumbent two units and fighting pays zero. Choose the Boolean meaning no fight."
  Hint (hidden := true) "Try `refine ⟨false, ?_⟩`."
  refine ⟨false, ?_⟩
  Hint "An action is best only if no alternative gives more."
  Hint (hidden := true) "Name an arbitrary alternative response to entry."
  Hint (hidden := true) "Try `intro b`."
  intro b
  Hint "Test the response already chosen as well as the other response."
  Hint (hidden := true) "Evaluate the second payoff for both cases of `{b}`."
  Hint (hidden := true) "Try `cases {b} <;> decide`."
  cases b <;> decide

NewDefinition GT.entry
