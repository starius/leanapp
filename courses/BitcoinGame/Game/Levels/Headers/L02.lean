import Game.Doc.Chain

World "Headers"
Level 2

Title "Invalid targets"

Introduction "A mainnet target must be positive and at most `2^224 - 1`. In the compact field the bit `0x00800000` is a sign bit. A set sign bit cannot give a permitted positive target here.

Consider three failures. The field 0 represents zero. In `0x03810000` the sign bit is set. The field `0x1e00ffff` has exponent 30, one more than the starting field, so it multiplies that initial magnitude by 256.

Show that `target` returns `none` in all three cases. This checks the field itself, before any comparison with a digest."

open Bitcoin

Statement : target 0 = none ∧ target 0x03810000 = none ∧ target 0x1e00ffff = none := by
  Hint (strict := true) "Reject the first field for its value, the second for its sign and the third for its magnitude."
  Hint (strict := true) (hidden := true) "Split off the zero case, leaving the other two comparisons together."
  Hint (strict := true) (hidden := true) "Enter `constructor`."
  constructor
  Hint (strict := true) "Zero fails the strict lower bound."
  Hint (strict := true) (hidden := true) "Evaluate the decoder at zero."
  Hint (strict := true) (hidden := true) "Enter `decide`."
  decide
  Hint (strict := true) "Both remaining fields have nonzero magnitude. They fail for different reasons."
  Hint (strict := true) (hidden := true) "Split the remaining conjunction."
  Hint (strict := true) (hidden := true) "Enter `constructor`."
  constructor
  Hint (strict := true) "After the exponent 03, the highest bit of 81 marks the sign."
  Hint (strict := true) (hidden := true) "Check that the signed field is rejected."
  Hint (strict := true) (hidden := true) "Enter `decide`."
  decide
  Hint (strict := true) "Increasing the exponent by one byte puts this magnitude beyond the mainnet limit."
  Hint (strict := true) (hidden := true) "Check the last rejection by evaluating `target`."
  Hint (strict := true) (hidden := true) "Enter `decide`."
  decide
