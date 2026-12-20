import Game.Levels.Coins.L01
import Game.Levels.Coins.L02
import Game.Levels.Coins.L03
import Game.Levels.Coins.L04
import Game.Levels.Coins.L05
import Game.Levels.Coins.L06

World "Coins"
Title "Unspent outputs"

Introduction "A transaction can *say* it spends output zero of transaction 42. A node must find that output in its own records. An **unspent transaction output** (UTXO) is an output still available for a future spend, subject to its conditions.

A node’s **view** maps each outpoint to `some coin` or `none`. The coin records its amount, spending condition, creation height and whether it came from a block reward. In this world the starting view contains exactly one coin.

| Outpoint | Before | After a successful payment |
|---|---|---|
| `⟨42, 0⟩` | 5,000 sats | absent |
| `⟨107, 0⟩` | absent | 4,700 sats |

We will explain the missing 300 sats and why a failed payment must leave the starting view available."
