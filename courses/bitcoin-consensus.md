# Bitcoin Consensus

An original Lean Offline course following a payment from bytes to chain context,
with **82 short proof exercises across 16 worlds**. Students learn to distinguish
a readable message, an eligible transaction, an authorized spend and a valid
extension of a chain. They do not need to learn a supporting library's API.

The reference is **Bitcoin mainnet and Bitcoin Core v28.0**. Small fixtures make
the steps readable; each world states its interfaces, assumptions and limits.
Basic lists, equality, cases and arithmetic are useful prerequisites.

No prior Bitcoin knowledge or other game is assumed. The first exercise explains
both arguments of the byte encoder, derives `500 = 244 + 1 * 256`, and shows the
two emitted bytes and their weights in a table. New representations, rule inputs
and notation are explained before later exercises use them. Each authored proof
checkpoint starts with conceptual guidance and offers two optional hints toward
the next command, including names chosen by the student.

| World | Subject |
|---|---|
| Bytes | Low-byte-first words, field widths and preserved suffixes |
| CompactSize | Length prefixes, canonical encoding and truncated fields |
| Transaction checks | Syntax versus eligibility, duplicate inputs and amount bounds |
| Transaction encoding | Inputs, outputs, witness structure and serialization |
| Coins | Previous outputs, coinbase maturity and guarded state changes |
| Script tokens | Data pushes, parsing and number/Boolean conventions |
| Script machine | Stack operations, branches and precise errors |
| Spending paths | Rule-set differences including witness and tapscript conditions |
| Signatures | Supplied verification interfaces and transaction-bound messages |
| Clocks | Absolute/relative locks, sequence values and contextual time |
| Commitments | Transaction/block commitments under stated hash interfaces |
| Block connection | Ordered checks, fees, subsidy and explicit resource budgets |
| Headers | Supplied hashes, targets, work and difficulty-related arithmetic |
| Competing histories | Valid candidates, cumulative work and ties |
| Rule history | Activation context and versioned rule families |
| Evidence | What a validator theorem or a test fixture actually establishes |

The course reuses selected executable protocol components and proves properties
of its teaching models. It is **not** an exhaustive consensus specification or
a Bitcoin Core equivalence proof, and it cannot validate real payments. Hash and
signature interfaces, omitted checks and historical-rule boundaries remain
explicit. A final conjunction of selected checks does not become a full block
validator just because those checks have proofs.

The [coverage map](BitcoinGame/coverage.json) links each world to its rule sources,
eras, BIPs, actual goals and missing checks. [Provenance and licenses](BitcoinGame/UPSTREAM.md)
record protocol code and fixture sources. Relay/mempool policy, wallets, mining
operations, networking and Lightning are separate subjects.

APK and desktop WebAssembly share the same course. The browser needs no node,
Python proof service, native crypto library, network oracle or live-chain data.
