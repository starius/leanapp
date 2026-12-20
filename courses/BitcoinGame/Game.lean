import Game.Levels.Bytes
import Game.Levels.Lengths
import Game.Levels.Transfers
import Game.Levels.Encoding
import Game.Levels.Coins
import Game.Levels.Tokens
import Game.Levels.Machine
import Game.Levels.Spending
import Game.Levels.Signatures
import Game.Levels.Clocks
import Game.Levels.Commitments
import Game.Levels.Connection
import Game.Levels.Headers
import Game.Levels.Histories
import Game.Levels.History
import Game.Levels.Evidence

Title "Bitcoin Consensus"

Introduction "Start with a pair of bytes. Follow one payment through a node’s checks, then decide which history the node can follow. Along the way you will distinguish a readable message, an authorized spend and a valid block.

Basic Lean experience with equations and lists will help. No Bitcoin, wallet or network access is needed. Start with Bytes."

Info "These exercises cover selected Bitcoin mainnet rules, using Bitcoin Core v28.0 as a reference. Small fixtures and explicit assumptions keep the proofs readable. The models are educational and cannot validate real funds.

Adapted protocol components come from [btclean](https://github.com/Roasbeef/btclean/tree/974a06a338b4acff0ea40cd2b14cb07f5d142e56) and [btc-verified](https://github.com/ProofOfKeags/btc-verified). See the [Bitcoin Improvement Proposals](https://github.com/bitcoin/bips) for further reading."

Languages "en"
CaptionShort "From transaction bytes to competing chains"
CaptionLong "Learn how Bitcoin nodes read transactions, check spending conditions, connect blocks and compare valid histories. Prove rules and test their boundaries on small examples."

Dependency Bytes → Lengths → Transfers → Encoding → Coins → Tokens → Machine → Spending → Signatures → Clocks → Commitments → Connection → Headers → Histories → History → Evidence

run_cmd do
  "Rules".markForTranslation

MakeGame
