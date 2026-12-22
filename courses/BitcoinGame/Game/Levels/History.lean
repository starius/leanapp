import Game.Levels.History.L01
import Game.Levels.History.L02
import Game.Levels.History.L03
import Game.Levels.History.L04
import Game.Levels.History.L05

World "History"
Title "Rules through time"

Introduction "Consensus rules have changed over Bitcoin’s lifetime. A **soft fork** tightens the rules used by upgraded nodes. **Activation** is the point at which a new restriction starts to apply. To check an old block we need historical context.

A client can also use known facts about old blocks to simplify **replay**, the process of validating that history again. When revalidating old blocks, Core may switch a rule on even before its historical activation, as long as no known block in that range breaks it. A particular block may need an exception.

We will compare mainnet activation heights with the checks performed by Bitcoin Core v28.0. Heights and block identities are supplied historical inputs. We will not reconstruct how nodes originally determined activation."
