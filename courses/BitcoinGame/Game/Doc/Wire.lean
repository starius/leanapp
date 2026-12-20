import Game.Wire
import Game.Doc.Tactics
import GameServer

/-- `little n v` writes a word of `8 * n` bits as exactly `n` bytes, lowest place first. For instance, `little 2 258 = [2, 1]` because `258 = 2 + 256`. High zero bytes still occupy space. -/
DefinitionDoc Bitcoin.little as "little"

/-- `readLE n bs` reads the first `n` bytes of `bs`, starting with the ones place. Success gives `some (word, rest)`. Too few bytes give `none`. For example, `readLE 1 [7, 9] = some (7, [9])`. -/
DefinitionDoc Bitcoin.readLE as "readLE"

/-- `compact n` writes a count in its shortest CompactSize form. Values from 0 through 252 use one byte. Markers 253, 254 and 255 introduce 2, 4 and 8 little-endian bytes respectively. For example, `compact 256 = [253, 0, 1]`. -/
DefinitionDoc Bitcoin.compact as "compact"

/-- `readCount bs` reads one CompactSize prefix. It gives `some (count, rest)` when complete and minimal. It rejects missing bytes and longer encodings of a smaller value. It leaves any later fields untouched. -/
DefinitionDoc Bitcoin.readCount as "readCount"

/-- `wholeCount bs` accepts a count only when it consumes all of `bs`. For instance, `wholeCount [3] = some 3` and `wholeCount [3, 7] = none`. -/
DefinitionDoc Bitcoin.wholeCount as "wholeCount"

/-- `little_size n v` proves `(little n v).length = n` for a word `v` of `8 * n` bits. Use the number of bytes as the first argument. -/
TheoremDoc Bitcoin.little_size as "little_size" in "Rules"

/-- `read_little n v rest` proves `readLE n (little n v ++ rest) = some (v, rest)`. You may supply any trailing list, including `[]`. -/
TheoremDoc Bitcoin.read_little as "read_little" in "Rules"

/-- `read_compact n rest` proves `readCount (compact n ++ rest) = some (n, rest)`. A round trip recovers the count and preserves the next field. -/
TheoremDoc Bitcoin.read_compact as "read_compact" in "Rules"

/-- Given `h : readCount bs = some (n, tail)`, the proof `canonical bs n tail h` establishes `bs = compact n ++ tail`. The original prefix must be the shortest encoding. -/
TheoremDoc Bitcoin.canonical as "canonical" in "Rules"

/-- A list of bytes, written in the order they occur. Each entry is a `UInt8` between 0 and 255. For example, `[7, 9]` is a two-byte list and `[]` is empty. -/
DefinitionDoc Bitcoin.Bytes as "Bytes"
