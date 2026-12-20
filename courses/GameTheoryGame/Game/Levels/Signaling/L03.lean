import Game.Metadata

open GT

World "Signaling"
Level 3
Title "Hire after which signal?"

Introduction "Given a degree, the employer now believes the worker is high. Without a degree, the employer believes the worker is low. Here a belief is a function from a message to the type deemed certain. The rule `fun degree => degree` reads `true` as high and `false` as low.

The employer’s payoff `hiringPay high hire` is two for hiring a high type, negative one for hiring a low type and zero for declining. A hiring rule maps a message to a yes or no decision. The condition `receiverIC belief hire` asks whether the employer can gain by choosing a different response after any message. The letters IC stand for incentive compatibility.

Find a rule that passes both tests. The employer can use only the observed message."

/-- `hiringPay high hire` gives the employer two for hiring a high worker or negative one for hiring a low worker. Declining always earns zero. -/
DefinitionDoc GT.hiringPay as "hiringPay" insert "hiringPay"

/-- For each message `m` and hiring alternative `a`, compare `hiringPay (belief m) a` with `hiringPay (belief m) (hire m)`. Here `belief m` is the type believed certain. -/
DefinitionDoc GT.receiverIC as "receiverIC" insert "receiverIC"

Statement : ∃ hire, receiverIC (fun degree => degree) hire := by
  Hint "Is hiring profitable after both messages?"
  Hint (hidden := true) "Hire exactly when a degree indicates a high worker. Use a function returning the observed Boolean."
  Hint (hidden := true) "Try `refine ⟨fun degree => degree, ?_⟩`."
  refine ⟨fun degree => degree, ?_⟩
  Hint "An optimal response must be specified for every signal."
  Hint (hidden := true) "Name the observed message."
  Hint (hidden := true) "Try `intro m`."
  intro m
  Hint "Compare the plan with any other hiring decision after that same signal."
  Hint (hidden := true) "Introduce a possible response."
  Hint (hidden := true) "Try `intro a`."
  intro a
  Hint "Each message determines which worker type the employer expects."
  Hint (hidden := true) "Consider no degree and a degree separately."
  Hint (hidden := true) "Try `cases {m}`."
  cases m
  Hint "Without a degree the employer expects a loss from hiring."
  Hint (hidden := true) "Check declining and hiring against the planned refusal."
  Hint (hidden := true) "Try `cases {a} <;> decide`."
  cases a <;> decide
  Hint "With a degree the employer expects a profit from hiring."
  Hint (hidden := true) "Check both choices against the planned hire."
  Hint (hidden := true) "Try `cases {a} <;> decide`."
  cases a <;> decide

NewDefinition GT.hiringPay GT.receiverIC
