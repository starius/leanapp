# Bitcoin Consensus

This course contains 82 exercises in 16 worlds. A small payment links wire
encoding, a previous output, two scripts and the resulting coin set. Later
worlds introduce blocks, competing histories and implementation evidence.
The [coverage map](coverage.json) records the exact Lean statements, the
rules behind them and the limits of each model. These are selected mainnet
rules. The game cannot validate real payments or a complete chain.

The original lessons, hints, inventory documentation and teaching models
belong to Lean Offline and are distributed under the [MIT license](LICENSE).
The English source builds with Lean 4.36.0, GameServer and Mathlib pinned in
[the Lake manifest](lake-manifest.json). The app supplies translated text
separately. No node, wallet, native cryptography binding or external service
is required to play.

## Protocol modules

[Roasbeef/btclean](https://github.com/Roasbeef/btclean/tree/974a06a338b4acff0ea40cd2b14cb07f5d142e56/BtcLean)
contributed 24 Lean modules from the revision
`974a06a338b4acff0ea40cd2b14cb07f5d142e56`. This project is a fork of
[ProofOfKeags/btc-verified](https://github.com/ProofOfKeags/btc-verified).
We thank the contributors to both projects. The files under
[Game/Protocol/BtcLean](Game/Protocol/BtcLean) retain the original source
paths below that directory and the [Apache 2.0 license](LICENSE.btclean).
We ported from Lean 4.34.1 and changed the imports and file headers locally.
The original Lean namespace remains intact.

- The serialization subset keeps the list codecs and their round-trip and
  canonicality proofs. CompactSize omits the packed mirror and an unused
  opening-byte lemma. A direct arithmetic proof replaces the native
  bit-vector certificate for the one-byte branch.
- The Script subset keeps tokenization, the consensus interpreter and
  its checker interface. The number module keeps the executable definitions.
  We omitted unused number and deletion lemmas. In the operations module
  `grind` closes a rearrangement proof. The absolute-value opcode uses the
  integer conversion of `natAbs` to avoid a broad algebra import.
- The pure hash routines are dependencies of the opcode dispatch. We kept
  only the executable SHA-256 definitions and digest length results from that
  module. The course supplies explicit digest and verification parameters
  for transaction IDs and signing examples. No security property of these
  primitives is assumed as a Lean axiom.
- The spending, chain and ledger lessons use original limited teaching
  definitions. The imported interpreter evaluates one program. It does
  not by itself establish validity of an input, transaction or block.
  The signature-free legacy fixtures use a checker that rejects requests
  for signatures or lock times. The tapscript example examines a single
  conditional after the surrounding spend checks.

## Reference behavior and test cases

The reference client is [Bitcoin Core v28.0](https://github.com/bitcoin/bitcoin/tree/v28.0).
The course adapts two cases from zero-based entries 33 and 627 of its
[Script test file](https://github.com/bitcoin/bitcoin/blob/v28.0/src/test/data/script_tests.json).
The file's SHA-256 is
`195d1ae4c1701ffa4e4b0ac14ba2b451da0e73fb22292656cd0f2196a78010db`.
See [Bitcoin Core's MIT notice](LICENSE.bitcoin). Both cases use an ordinary
legacy conditional with no signatures. The test file's P2SH and STRICTENC
flags do not change these particular traces. We compare just their Boolean
outcomes. No full test-vector run or proof of equivalence to Core is implied.

Other transaction fixtures use invented identifiers, amounts and script
examples. The synthetic output scripts provide no protection for real funds.
Digest constants identify historical mainnet exceptions in display order.
The caller supplies ancestry and time context. Public references include
[the Core BIP index](https://github.com/bitcoin/bitcoin/blob/v28.0/doc/bips.md),
[mainnet parameters](https://github.com/bitcoin/bitcoin/blob/v28.0/src/kernel/chainparams.cpp),
[validation](https://github.com/bitcoin/bitcoin/blob/v28.0/src/validation.cpp)
and [Taproot deployment](https://github.com/bitcoin/bips/blob/master/bip-0341.mediawiki#deployment).
