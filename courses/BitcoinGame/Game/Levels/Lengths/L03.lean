import Game.Doc.Wire

World "Lengths"
Level 3

Title "Too many bytes"

Introduction "The reader `readCount bytes` expects one canonical CompactSize prefix. Success gives `some (count, rest)`. An incomplete or unnecessarily long encoding gives `none`.

For instance, both `[10]` and the payload in `[253, 10, 0]` suggest ten items. Only `[10]` is legal because ten fits in one byte. Requiring the shortest form gives each count a unique spelling.

Show why the same test rejects `[253, 252, 0]` even though both payload bytes are present."

open Bitcoin

Statement : readCount [253, 252, 0] = none := by
  Hint "The two payload bytes describe 252. Which shorter list already describes it?"
  Hint (hidden := true) "A two-byte payload is permitted only from 253. Check that the reader computes to `none`."
  Hint (hidden := true) "Enter `rfl`."
  rfl

NewDefinition Bitcoin.readCount
