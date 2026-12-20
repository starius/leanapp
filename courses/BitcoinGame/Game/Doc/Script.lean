import Game.Script
import Game.Doc.Transactions

/-- Read one opcode and any attached bytes. Failure means the encoded push is incomplete. -/
DefinitionDoc Bitcoin.readToken as "readToken"

/-- A stack item is false for zero, including negative zero. Any other number is true. -/
DefinitionDoc Bitcoin.truth as "truth"

/-- Run one ordinary legacy script on a stack, top first. In these examples the checker rejects all signatures and time requests. -/
DefinitionDoc Bitcoin.execute as "execute"

/-- Run the unlocking script, pass its main stack to the ordinary locking script and require a true top item. -/
DefinitionDoc Bitcoin.legacyPair as "legacyPair"

/-- Classify a recognized witness program by deployment, nesting, version and byte length. -/
DefinitionDoc Bitcoin.route as "route"

/-- For this public-key-hash template, require both a matching key hash and an accepted signature. -/
DefinitionDoc Bitcoin.keySpend as "keySpend"

/-- Build the BIP143 message for all outputs and inputs, using supplied aggregate digests and script code. -/
DefinitionDoc Bitcoin.witnessMessage as "witnessMessage"

/-- Construct the BIP341 default key-path message including its epoch, without an annex. -/
DefinitionDoc Bitcoin.tapMessage as "tapMessage"

/-- A successful token read consumes at least the opcode byte. -/
TheoremDoc Bitcoin.fewer as "fewer" in "Rules"
