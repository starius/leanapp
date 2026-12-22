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

Introduction "How does a Bitcoin node decide whether to accept a payment? A **node** is a computer running the rules. It reads a message, checks that the transaction may spend the earlier outputs it names, then checks the block that contains the new payment. Nodes that independently enforce the same rules can agree on a history. This is **consensus**.

Follow a fictional payment of 4,700 satoshis, the smallest units recorded by Bitcoin. You will start by reading two bytes and end by proving what a small validator checks. We supply the data. No wallet, network connection or previous Bitcoin course is needed.

In each level, read the example, predict the result and prove the goal shown after `⊢`. Enter tactics one step at a time. Open another hint when you need a nudge. The last hint for a step gives a command you can try. Basic Lean is enough. Start with **Bytes**."

Info "These exercises cover selected Bitcoin mainnet rules, using Bitcoin Core v28.0 as a reference. Small fixtures and explicit assumptions keep the proofs readable. The models are educational and cannot validate real funds.

Adapted protocol components come from [btclean](https://github.com/Roasbeef/btclean/tree/974a06a338b4acff0ea40cd2b14cb07f5d142e56) and [btc-verified](https://github.com/ProofOfKeags/btc-verified). See the [Bitcoin Improvement Proposals](https://github.com/bitcoin/bips) for further reading."

Languages "en"
CaptionShort "From transaction bytes to competing chains"
CaptionLong "Learn how Bitcoin nodes read transactions, check spending conditions, connect blocks and compare valid histories. Prove rules and test their boundaries on small examples."

Dependency Bytes → Lengths → Transfers → Encoding → Coins → Tokens → Machine → Spending → Signatures → Clocks → Commitments → Connection → Headers → Histories → History → Evidence

run_cmd do
  "Rules".markForTranslation

MakeGame
