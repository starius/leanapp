import Game.Metadata

open GT

World "Signaling"
Level 4
Title "Put the assessment together"

Introduction "An assessment combines the two strategies and beliefs. The goal asks for three functions in this order.

* `send t` tells whether worker type `t` gets a degree.
* `hire m` tells whether the employer hires after message `m`.
* `belief m` gives the type the employer believes certain after `m`.

For `senderIC send hire`, compare each worker’s planned payoff with `signalPay t m (hire m)` for every alternative message `m`. The employer’s rule stays fixed, so changing the signal may change the hiring decision. For `receiverIC belief hire`, check each employer response as before.

Finally `belief (send t) = t` requires correct inference for each type. Both types have positive prior probability and the two messages separate them, so neither message is left unused."

/-- For each type `t` and message `m`, compare `signalPay t m (hire m)` with `signalPay t (send t) (hire (send t))`. The employer’s action follows the signal actually sent. -/
DefinitionDoc GT.senderIC as "senderIC" insert "senderIC"

Statement : ∃ send hire belief : Bool → Bool, senderIC send hire ∧ receiverIC belief hire ∧
    ∀ t, belief (send t) = t := by
  Hint "Which three rules describe separation when a degree means high productivity and leads to hiring?"
  Hint (hidden := true) "Each rule maps `false` to `false` and `true` to `true`. Supply the three functions in order."
  Hint (hidden := true) "Try `refine ⟨fun t => t, fun m => m, fun m => m, ?_⟩`."
  refine ⟨fun t => t, fun m => m, fun m => m, ?_⟩
  Hint "First ask whether the workers actually want to send the predicted messages."
  Hint (hidden := true) "Split the sender’s incentives from the remaining conditions."
  Hint (hidden := true) "Try `constructor`."
  constructor
  Hint "The worker knows their own type when choosing a message."
  Hint (hidden := true) "Introduce the type."
  Hint (hidden := true) "Try `intro t`."
  intro t
  Hint "A worker can imitate the other type by sending a different message."
  Hint (hidden := true) "Introduce a possible message."
  Hint (hidden := true) "Try `intro m`."
  intro m
  Hint "Compare the wage net of tuition with the payoff from no degree for each type."
  Hint (hidden := true) "Check the four combinations of type and message."
  Hint (hidden := true) "Try `cases {t} <;> cases {m} <;> decide`."
  cases t <;> cases m <;> decide
  Hint "Two questions remain. Is hiring optimal, and are the employer’s beliefs accurate?"
  Hint (hidden := true) "Split the response and inference tests."
  Hint (hidden := true) "Try `constructor`."
  constructor
  Hint "The employer acts after seeing the signal."
  Hint (hidden := true) "Introduce the observed message."
  Hint (hidden := true) "Try `intro m`."
  intro m
  Hint "The employer can reconsider its hiring decision at either signal."
  Hint (hidden := true) "Name an alternative action."
  Hint (hidden := true) "Try `intro a`."
  intro a
  Hint "Hiring pays only for the type believed to have a degree."
  Hint (hidden := true) "Compare both actions after each possible message."
  Hint (hidden := true) "Try `cases {m} <;> cases {a} <;> decide`."
  cases m <;> cases a <;> decide
  Hint "Does inferring a type from its own chosen signal recover that type?"
  Hint (hidden := true) "Fix one arbitrary worker type."
  Hint (hidden := true) "Try `intro t`."
  intro t
  Hint "Sending the signal and interpreting it both preserve the Boolean."
  Hint (hidden := true) "The two identity functions reduce to their input."
  Hint (hidden := true) "Try `rfl`."
  rfl

Conclusion "If both types sent the same signal, the employer might remain uncertain about productivity. Such pooling can require probabilities between zero and one and a belief after an unused signal. Our Boolean beliefs describe only certainty."

NewDefinition GT.senderIC
