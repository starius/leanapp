import Game.Metadata

open GT

World "Signaling"
Level 3
Title "Hire after which signal?"

Introduction "A hire earns `2` for a high worker and loses `1` for a low worker. Refusing pays zero. Construct an optimal hiring rule given the separating beliefs."

/-- Hiring a high type earns the employer `2`. Hiring a low type loses `1`. Refusing to hire pays zero. -/
DefinitionDoc GT.hiringPay as "hiringPay" insert "hiringPay"

/-- The employer’s action is optimal after every message under a belief assigning probability one to the indicated type. -/
DefinitionDoc GT.receiverIC as "receiverIC" insert "receiverIC"

Statement : ∃ hire, receiverIC (fun degree => degree) hire := by
  Hint "Use a rule that hires degree holders only, then check both signals and both possible responses."
  refine ⟨fun degree => degree, ?_⟩
  intro m a
  cases m <;> cases a <;> decide

NewDefinition GT.hiringPay GT.receiverIC
