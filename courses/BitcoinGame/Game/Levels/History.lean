import Game.Levels.History.L01
import Game.Levels.History.L02
import Game.Levels.History.L03
import Game.Levels.History.L04
import Game.Levels.History.L05

World "History"
Title "Rules through time"

Introduction "Consensus rules have changed over Bitcoin’s lifetime. A **soft fork** tightens the rules used by upgraded nodes. **Activation** is the point at which a new restriction starts to apply. To check an old block we need historical context.

A client can also use known facts about old blocks to simplify **replay**, the process of validating that history again. A replay flag can be enabled for a range where it does not change the outcome for known blocks. A particular block may need an exception.

We will compare mainnet activation heights with the checks performed by Bitcoin Core v28.0. Heights and block identities are supplied historical inputs. We will not reconstruct how nodes originally determined activation."
