# Lean game discovery

The current ranked inventory is **lean-game-integration-2026-12-20-v2.md** (also
CSV and detailed JSON). It contains 137 entries: 67 course candidates, five
special formats, eight small prototypes, and 57 variants/translation reuse
opportunities. These are estimated integration efforts, not build certifications.

- `github-searches/lean-game-search.json`: original public repository search,
  preserved byte-for-byte. Its old code queries were unverified and returned zero.
- `github-searches/lean-game-search2.json`: verified code-search export, preserved
  byte-for-byte. Seven queries succeeded; the broad cryptography query failed
  after four pages and retains partial results. Every global match in this export
  is marked as a fork; this does not establish original-course coverage.
- `lean-game-projects-2026-12-20.json`: all **818 unique repository matches**, with
  query/file evidence, classifications and links to the integration assessment.
  A separate canonical-parent follow-up records `kbuzzard/FilterGame`.
- `lean-game-integration-2026-12-20-v2.json`: full version/language/license/source
  notes, 46 additional source inspections, reviewed commits and archive hashes.
  The original FilterGame has 22 reachable levels; IainMcWhinnie's fork adds four
  FunctionWorld lessons. German catalogs require a coverage review.
- `lean-game-integration-2026-12-20.{csv,json}` and
  `lean-games-2026-12-20.json`: earlier dated assessments, retained as snapshots.

`tools/merge_game_searches.py` can reproduce the raw merged metadata from the two
exports; the saved classifications and canonical-parent follow-up are later
review annotations. `tools/search_lean_games.py` now queries original courses and
forks separately, since the real second export exposed a fork-coverage gap.
An authenticated rerun is optional; no credentials are stored in these files.

Source inspection does not certify compilation, complete reference proofs,
localization coverage, redistribution rights for every asset, or Android/browser
compatibility. Translation catalogs may be partial or stale. The cryptography
assessment covers metadata and correctness/security-proof teaching material only.
No ready bioinformatics or dedicated Nash-equilibrium GameServer course was
identified in these exports; keyword matches alone do not establish a course.

The first three selected integrations are pinned once in `content/games.json`, with
build inputs generated in `nix/sources.json`; APK and web consume the same finalized
content. All 233 new native references passed, as did 46 browser boundary references across
23 worlds. Actual APK/web catalog and new-game text/source parity also passed.
`game-integration-validation-2026-12-20.json` preserves the per-level evidence,
artifact hashes and limits; `IMPLEMENTATION.md` explains the integration. Android
device testing and native-speaker translation review remain pending. The two
`abstract-algebra-browser-memory*-2026-12-20.json` files preserve fresh-process
cold/cached memory and first-proof timings.

The independent **Astra 6.3 Ultra review** is in
`new-games-astra-review-2026-12-20.md`. It compares the two quantum curricula,
reviews the three courses and baseline translation failures, and ranks future
additions by educational value as well as engineering cost. The 0.7.1 update
corrects selected strings and mathematical-product terminology and uses English
fallback for detected damaged entries. This does not certify the remaining prose.

The subsequent 0.8.0 integration adds Physics, Three-Valued Semantics and
Microeconomics. Its [review](physics-semantics-microeconomics-2026-12-20.md) and
[validation record](physics-semantics-microeconomics-validation-2026-12-20.json)
cover all 77 new reference proofs in native Lean and browser WebAssembly.

The [domain-course plan](domain-courses-plan-2026-12-20.md), developed with three
Astra 6.3 Ultra research/review agents, proposes section-by-section courses in
Game Theory, cryptographic correctness/security proofs, Bioinformatics and
Bitcoin consensus, plus a separate advanced determinacy/choice/analysis course.
Its [35-candidate source ledger](domain-course-candidates-2026-12-20.json) records
exact source pins, versions, licenses, useful modules and important gaps. These
are planning/source-inspection results, not new builds or implemented games.

The subsequent [Game Theory and Bitcoin Consensus implementation report](game-theory-bitcoin-implementation-2026-12-20.md)
describes the 165 exercises across 35 worlds, the scope of the proofs,
shared local source builds, translations and validation results.

The [iPhone feasibility note](ios-feasibility-2026-12-26.md) records existing iOS
ports of Lean, the limits of iOS that matter here, the licence question for the
App Store and a first experiment. Nothing was built for iOS.
