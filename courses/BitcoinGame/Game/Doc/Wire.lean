import Game.Wire
import Game.Doc.Tactics
import GameServer

/-- A fixed-width word written least significant byte first. A word of width `8 * n` occupies `n` bytes. -/
DefinitionDoc Bitcoin.little as "little"

/-- Read a fixed number of bytes in little-endian order, returning the word and any unused bytes. -/
DefinitionDoc Bitcoin.readLE as "readLE"

/-- The shortest CompactSize encoding of an unsigned 64-bit count. -/
DefinitionDoc Bitcoin.compact as "compact"

/-- Read a canonical CompactSize prefix, leaving any remaining bytes untouched. -/
DefinitionDoc Bitcoin.readCount as "readCount"

/-- Read one CompactSize count and require the input to end there. -/
DefinitionDoc Bitcoin.wholeCount as "wholeCount"

/-- Writing a word of `8 * n` bits produces exactly `n` bytes. -/
TheoremDoc Bitcoin.little_size as "little_size" in "Rules"

/-- Reading a fixed-width encoding recovers the word and preserves the suffix. -/
TheoremDoc Bitcoin.read_little as "read_little" in "Rules"

/-- Reading an encoded count recovers the count and every byte that follows it. -/
TheoremDoc Bitcoin.read_compact as "read_compact" in "Rules"

/-- Every successful count parse splits the input into the shortest encoding and the reported suffix. -/
TheoremDoc Bitcoin.canonical as "canonical" in "Rules"
