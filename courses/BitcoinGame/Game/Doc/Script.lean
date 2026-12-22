import Game.Script
import Game.Doc.Transactions

/-- `readToken op bs` reads the instruction starting with opcode `op` and any data it requires from `bs`. A successful result is `some (token, rest)`. A truncated push gives `none`. -/
DefinitionDoc Bitcoin.readToken as "readToken"

/-- `truth bs` tests a stack item as a Boolean. Empty bytes, all zero bytes and negative zero are false. For example, `truth [128] = false` even though one bit is set. -/
DefinitionDoc Bitcoin.truth as "truth"

/-- `execute code stack` runs one legacy script with the stack top on the left. A successful trace yields `.ok stack`. An error yields `.error reason`. It applies the consensus rules for scripts that are in force today, including NULLDUMMY (BIP147). The supplied checker rejects all signature and lock requests in these examples. -/
DefinitionDoc Bitcoin.execute as "execute"

/-- `legacyPair unlock lock` passes the first program’s stack to the second, then checks for a true top item. This example only handles ordinary legacy outputs without P2SH or witness processing. -/
DefinitionDoc Bitcoin.legacyPair as "legacyPair"

/-- `route active nested version size` selects rules for a recognized witness program. The Booleans say whether Taproot is active and whether P2SH wraps the program. The size is in bytes. A route only selects the next checks. -/
DefinitionDoc Bitcoin.route as "route"

/-- `keySpend auth expected msg sig key` tests that the key hashes to `expected` and the supplied verifier accepts `sig` for `msg` and `key`. The caller handles parsing, signature encoding and message construction. -/
DefinitionDoc Bitcoin.keySpend as "keySpend"

/-- `witnessMessage c` serializes the selected BIP143 fields for witness version 0 with sighash type `SIGHASH_ALL`, which covers all outputs, and the usual aggregate input digests. The caller supplies those digests and the appropriate script code. -/
DefinitionDoc Bitcoin.witnessMessage as "witnessMessage"

/-- `tapMessage c` serializes the 175-byte input to the tagged hash for the default Taproot key path without an annex. It includes the epoch byte, the sighash type, transaction fields, five digests, spend type and input index. -/
DefinitionDoc Bitcoin.tapMessage as "tapMessage"

/-- Given a successful token read `h`, the proof `fewer h` says that the remaining list is shorter than the opcode and its original suffix together. This gives progress even for a token with no data. -/
TheoremDoc Bitcoin.fewer as "fewer" in "Rules"

/-- The token `⟨op, data⟩` stores the opcode and the bytes it takes as data. The next unread instruction belongs in the remaining list. -/
DefinitionDoc Bitcoin.Instruction as "Instruction"

/-- A supplied pair of functions. `keyHash` maps a public key to a 160-bit digest. `verify` checks a message digest, signature and public key in that order. -/
DefinitionDoc Bitcoin.Auth as "Auth"

/-- `scriptInt bs` reads a Script number from little-endian bytes with the sign in the highest bit of the last byte. For example, `[129]` represents −1. -/
DefinitionDoc Bitcoin.scriptInt as "scriptInt"

/-- `topTrue result` requires a successful execution with at least one stack item whose top value passes `truth`. It does not require exactly one item. -/
DefinitionDoc Bitcoin.topTrue as "topTrue"

/-- Our payment input references `old`. Its unlocking bytes `[82, 83]` push 2 and 3. The sequence is final and its witness list is empty. -/
DefinitionDoc Bitcoin.sourceInput as "sourceInput"

/-- `scriptHashGates pushOnly hashMatches innerAccepted` combines three required P2SH verdicts supplied by the surrounding checks. All three must be true. -/
DefinitionDoc Bitcoin.scriptHashGates as "scriptHashGates"

/-- `tapPath items` classifies the remaining Taproot witness after annex removal. Zero items are missing evidence, one selects the key path and two or more select the script path. -/
DefinitionDoc Bitcoin.tapPath as "tapPath"

/-- `tapIf item` tests one conditional under Tapscript. Only the empty item and `[1]` are valid conditions. The example assumes Tapscript has already been selected. -/
DefinitionDoc Bitcoin.tapIf as "tapIf"

/-- `strictEncoding bytes` tests a legacy signature including its sighash type byte against the strict DER layout. This answers only the format question. -/
DefinitionDoc Bitcoin.strictEncoding as "strictEncoding"

/-- `v0Example value` builds a sample BIP143 context for the outpoint `old` with the given amount and one byte of script code. Its digest fields are placeholders. -/
DefinitionDoc Bitcoin.v0Example as "v0Example"
