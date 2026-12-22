import Game.Levels.Lengths.L01
import Game.Levels.Lengths.L02
import Game.Levels.Lengths.L03
import Game.Levels.Lengths.L04
import Game.Levels.Lengths.L05
import Game.Levels.Lengths.L06

World "Lengths"
Title "CompactSize"

Introduction "A four-byte sequence number is always four bytes long. A payment can have one input or a thousand. How can a reader tell how many inputs to expect?

**CompactSize** writes a nonnegative count using a short form for small values. Read the first byte to learn how to continue. A **marker** byte tells you how many bytes follow. Those bytes, called the **payload**, hold the count.

| First byte | What to read |
|---|---|
| 0 through 252 | The byte itself is the count |
| 253 | 2 more bytes |
| 254 | 4 more bytes |
| 255 | 8 more bytes |

Read a payload in little-endian order. Bitcoin accepts only the shortest possible form, called the **canonical** encoding. A later check may impose a smaller limit on the number of items in a particular field."
