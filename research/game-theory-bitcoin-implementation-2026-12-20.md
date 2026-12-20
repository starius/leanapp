# Game Theory and Bitcoin Consensus

The [shared catalog](../content/games.json) for Lean Offline 0.9.0 has **19 games and 1,354
levels**. Two original university courses add 165 proof exercises across
35 worlds. Game Theory follows Microeconomics in the catalog. Bitcoin
Consensus follows Program Verification. Each course introduces its subject
through decisions students can analyze before asking them to write a proof.

| Course | Worlds | Levels | Useful preparation | What students investigate |
|---|---:|---:|---|---|
| [Game Theory](../courses/game-theory.md) | 19 | 83 | Functions, cases, quantifiers, fractions and inequalities | Why two firms might both decline to cooperate even when cooperation would benefit both |
| [Bitcoin Consensus](../courses/bitcoin-consensus.md) | 16 | 82 | Lists, equality, cases and arithmetic | Which checks take a payment from readable bytes to a spend in a candidate chain |

## What the proofs establish

**Game Theory.** Students work from payoffs and unilateral deviations to
best responses, lotteries, mixing and minimax bounds. They compare credible
continuations in bargaining, distinguish information sets from observed
histories, and check incentives under repetition, hidden types, signaling
and auctions. A mediator example proves that a joint distribution differs
from the product of its marginals and checks both players’ incentives to
follow private recommendations. Cooperation, matching, congestion and
evolutionary stability use concrete finite examples.

The [equilibrium capstone](../courses/GameTheoryGame/Game/Levels/Existence/L05.lean)
assumes both players’ probabilities are fixed by the stated adjustment.
For two actions each, it rules out every profitable unilateral mixed
deviation. Existence of a fixed point remains a separate mathematical
input. Two optional worlds prove determinacy for a two-move Boolean game
and give strategies and finite-prefix certificates for examples of infinite
play. Borel determinacy and the axiom of determinacy are discussed in prose.
No determinacy axiom is added. The [goal map](../courses/GameTheoryGame/coursecoverage.json)
and [source notes](../courses/GameTheoryGame/UPSTREAM.md) detail the examples
and the reuse of four EconCSLib modules and the Lean Odyssey progression.

**Bitcoin Consensus.** Students follow selected mainnet rules with Bitcoin
Core v28.0 as the reference. They examine encoding, previous outputs, Script
execution and spending paths, then locks, commitments, block connection,
headers, cumulative work and activation. The course ports 24 btclean modules
and compares two legacy Script outcomes with published Core cases.
Transaction and signature examples use supplied digest and verification
interfaces. No wallet, node or network connection is required.

The [final exercise](../courses/BitcoinGame/Game/Levels/Evidence/L04.lean)
proves that an executable check accepts exactly the budgets satisfying four
bounds on weight, signature-operation cost, fees and the coinbase claim.
It assumes correctly measured inputs. This leaves full consensus validation,
equivalence to Bitcoin Core and validation of real payments outside the
result. The [rule map](../courses/BitcoinGame/coverage.json) lists omissions
by world. The [source notes](../courses/BitcoinGame/UPSTREAM.md) record the
port, fixture provenance, exact upstream revisions and licenses.

## Shared build and review

Both courses use Lean 4.36.0. The [local source workflow](../courses/README.md)
records each course’s file list in [the Nix inputs](../nix/sources.json).
The catalog’s `commit` field for these entries is a SHA-256 digest of the
selected local sources. Nix and the manual builder check the same inputs.
The derivation paths for all 17 existing games stayed identical on
`x86_64-linux` and `aarch64-linux`.

| Authored course | Local source SHA-256 |
|---|---|
| Game Theory | `5d052591a285fbfeefc29e68269a630f0bf724a233104379d99f0e045f3ec159` |
| Bitcoin Consensus | `375a214a47d92a78ebfd25ed36d748800c0d42693e742952827632258fa0c574` |

Codex and Astra 6.3 Ultra reviewed the exercises, mathematical assumptions
and translation context. English is the source language. The [18 translation
catalogs](../content/i18n/LeanOffline/) cover German, Spanish, French, Italian,
Korean, Brazilian Portuguese, Russian, Ukrainian and Simplified Chinese.
Every language has 401 Game Theory texts and 350 Bitcoin texts, for **6,759
translations**. All catalogs passed checks for keys, source references,
protected code, markup and conversion to JSON. Native-speaker review and
testing on an Android device remain pending.

The final UI checks also exposed a shared-client bug: selecting Game Theory’s
Strategies category and switching to Bitcoin left an empty theorem list.
[Category selection](../client/inventory-category-selection.patch) now accepts
a remembered category only while it is available, then falls back to the
level’s valid category or the first available one. The fix applies to Android
and desktop. The [browser regression](../web/tests/browser-course-content.mjs)
reads [expectations derived from shared content](../web/tests/course-content-cases.py)
and checks the actual transition with Russian and Ukrainian labels.

## Validation

The [machine-readable record](game-theory-bitcoin-validation-2026-12-20.json)
contains the pinned inputs, individual exercise results, source axiom audits,
translation checks, package checks and measurements.

- Native replay of the final packed content accepted all **165 references**.
  Empty submissions left goals and invalid submissions were rejected at every
  level. Both courses passed a first-level revisit.
- Desktop Chromium 159 WebAssembly accepted all **165 references** using local
  files only. Empty and invalid submissions were checked at all 35 world
  starts; both courses passed a first-level revisit. Imported libraries and
  exercised source files were checked against the release content. The final
  translated metadata differs only in its available-language list.
- The original Signatures 4 reference exceeded the browser call stack while
  reducing a 175-byte message. Its replacement uses component lengths for the
  **same statement**. It passes full native/browser replays and a separate
  final-bundle check. A manually entered byte-by-byte `rfl`, or another deeply
  recursive player proof, can still reach browser limits.
- Source builds audited 86 Game Theory declarations, including all 83 level
  statements, and 469 Bitcoin/protocol/audit declarations. Their dependencies
  were limited to the usual `propext`, `Classical.choice` and `Quot.sound`.
  No determinacy axiom was added. Inventory audits found no issues; interpreted
  IR checks found zero missing callees in both final packed courses.
- All 35 worlds have titles and introductions. All 18 dictionaries cover their
  exact Nix-generated templates. Russian/Ukrainian titles and category
  navigation were checked in the real UI, including the single-category
  Bitcoin list after leaving Game Theory. Both courses’ first exercises were
  submitted through the UI and saved their completed progress. Real copy and
  denied-clipboard fallback checks passed.
- 65 host unit tests, 20 Nix catalog tests, 13 Node web tests, 10 Python web
  tests and seven APK-comparison fixture cases passed. Android JVM tests
  passed. APK/web parity checked all 19 catalog entries and **5,882 shared
  JSON, source and image files**. Signing, alignment, unsigned-plus-signature
  comparison and ZIP CRC checks passed.

Native-speaker review, Android-device execution and other browser engines were
not tested. A successful source build or Chromium run does not certify those.

## Resources

Each course used a fresh dedicated Chromium profile and two starts of its first
exercise. These times end when the reference proof is complete; they are not
measurements of when the editor first becomes available. The first start used
an empty browser library cache; the second reused its disk cache.

| First exercise | First proof, cold cache | Second start, warm cache | Largest renderer RSS before / after requested JS GC |
|---|---:|---:|---:|
| Game Theory | 39.6 s | 22.8 s | 3.41 / 3.33 GiB |
| Bitcoin Consensus | 36.7 s | 21.5 s | 3.31 / 3.31 GiB |

Two starts do not establish latency percentiles. Renderer RSS samples are not a
peak, a memory cap or whole-system usage. CPU/OS cache conditions were not
controlled, and these are not Android estimates. Memory use remains high.
This release retains the 0.8.0 WebAssembly engine and runtime; its six native
engine libraries are also byte-identical. It does not claim an engine-level
memory improvement. The record also preserves explicitly partial samples from
a longer Bitcoin replay in a reused validation profile.

## Illustrations and artifacts

Built-in imagegen created both original covers. Their saved paths are
`/home/user/leanapp/content/covers/game-theory.png` and
`/home/user/leanapp/content/covers/bitcoin.png`.
The [cover record](../content/covers/README.md) contains the exact final prompts
and provenance; APK and web use the same assets.

The signed APK uses the existing Lean Offline key. Its certificate SHA-256 is
`99ae6eb4ce37628d8eb8cf07ef1962bba41b5deb36da082d2a1297ede2ab2b31`.
The desktop ZIP contains 6,174 files and needs only a static local HTTP server;
Lean executes in the browser.

| Artifact | Bytes | SHA-256 |
|---|---:|---|
| `/home/user/leanapp/build/lean-offline-0.9.0.apk` | 526,950,027 | `1e26b07c270666d4476d717e5d0620d057b67e9c1dba5b9e18dd995333389487` |
| `/home/user/leanapp/build/lean-offline-desktop-0.9.0.zip` | 930,505,634 | `27c93f0cb79e04c6813f2dd7f0226555a257c1ce421bbcf2c340688ba3687003` |

Unsigned APK and Android notices are also saved under `/home/user/leanapp/build/`;
the validation record lists their exact paths and hashes. No deployment or push
was performed.

## Commit history and standing rules

The unpublished range starting with “Reduce browser memory and validate the
complete desktop catalog” was reworded: five long messages were wrapped across
14 rewritten commits. Every tree and author/committer field was preserved.
The old tip remains at `refs/backup/before-commit-message-wrap-20261220`.
Commit `43cc9c5` added [AGENTS.md](../AGENTS.md) with the user’s standing rules,
including 72-column commit prose, subject-first teaching, shared content,
languages, covers, signing, paths and committing completed deliveries.
