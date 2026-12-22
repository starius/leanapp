import Game.Metadata

open GT

World "Bargaining"
Level 4
Title "Solve the bargaining tree"

Introduction "A complete response plan gives an answer after each possible offer. In `bargaining offer plan`, the first condition says `plan o` maximizes the responder’s share after every offer `o`. The second says the proposer cannot keep more by changing the offer while the response function stays fixed.

Find both the proposed offer and the function. A proposer who offers two keeps four if accepted. Offering three leaves three. Use what you learned about acceptance at both decisions."

/-- In `bargaining offer plan`, `plan` maps each possible offer to an acceptance decision. The responder must do best after each offer. The proposer compares offers using that same plan. -/
DefinitionDoc GT.bargaining as "bargaining" insert "bargaining"

Statement : ∃ offer plan, bargaining offer plan := by
  Hint "Start with the responder’s choice after each offer. Which offer then leaves the proposer more?"
  Hint (hidden := true) "The constant function `fun _ => true` accepts either offer. Supply the offer first and this whole function second."
  Hint (hidden := true) "Try `refine ⟨false, fun _ => true, ?_⟩`."
  refine ⟨false, fun _ => true, ?_⟩
  Hint "Two kinds of decisions need to be optimal."
  Hint (hidden := true) "Split the responder’s test from the proposer’s test."
  Hint (hidden := true) "Try `constructor`."
  constructor
  Hint "The responder must act optimally even at the offer that is never made."
  Hint (hidden := true) "Fix an arbitrary offer."
  Hint (hidden := true) "Try `intro o`."
  intro o
  Hint "Compare the planned acceptance with any possible response."
  Hint (hidden := true) "Name a candidate alternative response."
  Hint (hidden := true) "Try `intro a`."
  intro a
  Hint "At either offer, accepting is at least as good as any response, including accepting itself."
  Hint (hidden := true) "Split on both the observed offer and the alternative response. Each of the four comparisons is numerical."
  Hint (hidden := true) "Try `cases {o} <;> cases {a} <;> decide`."
  cases o <;> cases a <;> decide
  Hint "Now stand at the start of the game. The proposer considers another offer under the same response plan."
  Hint (hidden := true) "Introduce a possible alternative offer."
  Hint (hidden := true) "Try `intro o`."
  intro o
  Hint "Does any accepted offer leave the proposer more than four?"
  Hint (hidden := true) "Compare what the proposer keeps under both choices of `{o}`."
  Hint (hidden := true) "Try `cases {o} <;> decide`."
  cases o <;> decide

Conclusion "The proposer keeps four and the responder gets two. The full proof also explains why the responder would accept three, even though that offer is never made."

NewDefinition GT.bargaining
