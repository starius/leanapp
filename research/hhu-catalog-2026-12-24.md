# HHU catalog comparison and offline editions, 24 December 2026

## What was missing

On 24 December the [HHU catalog endpoint](https://adam.math.hhu.de/api/games)
returned 14 featured repositories. Matching owner and repository without
regard to case found 12 in the existing shared catalog. The two additions
from this endpoint are Real Analysis and Verbose Reintroduction to Proofs.

| HHU repository | Lean Offline before this change |
| --- | --- |
| hhu-adam/robo | Included |
| leanprover-community/nng4 | Included |
| alexkontorovich/realanalysisgame | Added in this change |
| djvelleman/stg4 | Included |
| trequetrum/lean4game-logic | Included |
| emilyriehl/reintroductiontoproofs | Included |
| jadabouhawili/knightsandknaves-lean4game | Included |
| zrtmrh/linearalgebragame | Included |
| k88-b/numbertheorygame | Included |
| emilyriehl/verbosereintroductiontoproofs | Added in this change |
| githubavailable/programverificationgame | Included |
| mmasdeu/geometry | Included |
| andrewpringle/lean-server-vector-calculus-game | Included |
| tachyonicbytes/lean4quantum-game | Included |

The [public landing page](https://adam.math.hhu.de/) also has a separate
external-games section. Its deployed client (`/assets/index-BxGiLsWZ.js`)
renders the `externalGames` array from the [site configuration](https://adam.math.hhu.de/api/config).
The array contained exactly one card, titled “Probability Game” in English
and “Wahrscheinlichkeitsspiel” in German. It points to the
[Probability Game at Freiburg](https://lean.mathematik.uni-freiburg.de/pg/).
That course runs a different client and needed a GameServer edition.
It is the third addition. These counts describe the public cards on the day
of the check. Users can also load unfeatured GitHub repositories by name.

The shared configuration now contains 22 games. The three new entries
come last in build order to reuse the existing Nix builds. In the student
catalog the two editions of Reintroduction to Proofs are adjacent.
Probability precedes game theory. Real Analysis precedes vector calculus.
All three use the existing local Lean 4.36.0 engine, Mathlib
`fc4f59e577feb1a4956671bc04ac18aaaf8cd842` and GameServer
`8d7bd73afb67c560c277570e3f513a4a354a00e4` where required by their
manifests. The source pins and package hashes are shared by Android and
desktop. An upstream save is not guaranteed to match this edition.

## Probability

Peter Pfaffelhuber's [course revision](https://github.com/pfaffelh/probability-game/tree/a2d7427fa50479c4537e157672bdca14cf921034)
is Apache-2.0, in English and German, with eight worlds and 121 exercises.
It uses Verso, a hosted REPL and the author's Journal library. The offline
patch keeps the probability rules and adapts the draw notation and the
relevant proved facts from the Apache-2.0
[Journal source](https://github.com/pfaffelh/journal/blob/24383aa87db95880373c5aec17ae5b270395146c/Journal/Notes/RandDoUnbundled.lean).
The original Galton board image serves as the catalog cover.

Eighteen circuit problems and two distribution boards include worked
examples or truth tables followed by their Lean proof. Four tactic quizzes
ask for a prediction and a proof of the conjunction of the successful cases.
The original draggable boards, graphical checker and separate response
scoring are absent. The proof target can reveal a quiz answer. The
[mathematical review](probability-port-review-2026-12-24.md) describes
the comparison of all 117 non-quiz statements, verification of the 21 quiz
choices and 20 truth-table rows, axiom checks and real native hint probes.
It links the audit program and machine-readable results.

## Real Analysis

Alex Kontorovich's [main branch at inspection](https://github.com/AlexKontorovich/RealAnalysisGame/tree/930c38333b2edcc3ad27c5f68b9f09210cfaaf62)
used Lean 4.26. The shared build pins the [4.36 port from PR 131](https://github.com/AlexKontorovich/RealAnalysisGame/tree/ec73ebcb9fb08c8e6dfe9ee9db01aaf4802690c4)
under Apache-2.0. Its English course contains 25 lectures and 19 exercise
sets, covering 139 playable levels. The historical v0.4.0 exclusion in
`IMPLEMENTATION.md` describes the uncorrected port.

The offline patch supplies proofs in the following 16 active source files
that had admitted steps or helper claims. The pin also contained two
unimported draft modules with placeholders, excluded here from the shipped
source. The open-ball exercise in problem set 24 now has a game statement
with its original mathematical goal.

| Lecture or exercise set | Work completed |
| --- | --- |
| 15.1 | Rational representatives of limits of Cauchy sequences |
| 17.4 | Comparison with a telescoping series |
| 18.1–2, problem set 18.6–7 | Absolute convergence, alternating series and even/odd partial sums |
| 19.4 | Rearrangement of a conditionally convergent series |
| Problem set 22.2–3 | Continuity and differentiability, with explicit estimates |
| 23.1–3 | Refinement of Riemann sums, convergence and uniform continuity on compact sets |
| 24.3–4 | Least upper bounds by bisection and finite subcovers of a closed interval |
| 25.1–2 | Integration of uniform limits and the intermediate value theorem |

Lecture 15 uses Mathlib's existing complete real numbers to assign a real
limit to rational Cauchy sequences. Students construct the rational
representative for the limit of the given real sequence by a diagonal
argument. This formalization assumes the complete real model. Lecture 17
establishes convergence of the given series without evaluating its sum.
For Lecture 19 the proof draws on Meta Platforms, Inc. and affiliates'
Apache-2.0 [ATLAS theorem](https://github.com/Deicyde/atlas-lean/blob/035e1808ca0c8983682b74153a02628d616d77ce/MathlibExt/Analysis/Series/RiemannRearrangement.lean).
Its proof and the estimates for Lecture 23 are compiled in imported modules
so that opening an exercise does not re-elaborate the long imported proofs.
The [series review](hhu-verbose-and-series-review-2026-12-24.md)
documents the source and adaptation.

The game contains its own illustrated cover and lecture diagrams.
Unreferenced Keynote source files are omitted from the exported image
directory. Three optional video links now use plain link text so the
course can open without fetching remote thumbnails. Viewing an external
link itself still requires network access.

## Verbose Reintroduction to Proofs

Emily Riehl's [game revision](https://github.com/emilyriehl/VerboseReintroductionToProofs/tree/f2147dee31b151c68b98d41bcad3ba01c4ab04ac)
supplies 158 levels in 17 worlds with a controlled-English proof language.
The mathematical progression parallels the standard Reintroduction to
Proofs. The game uses MIT and Apache-2.0 material, including the
[Verbose Lean port](https://github.com/emilyriehl/verbose-lean4/tree/9001404e85b2363e98c79f98447e4762e3a118fe).
The original cover is bundled. The [dedicated review](hhu-verbose-and-series-review-2026-12-24.md)
covers the testing axiom removed from the upstream implementation,
validation and limitations.

## Native checks and limitations

All 189 modules in the Analysis import closure were scanned after removing
nested comments, line comments and string literals. No admitted proofs or
axiom declarations remained in that code. Lean's axiom reports for the 67
named game theorems mention only `propext`, `Classical.choice` and
`Quot.sound`. The other levels include anonymous statements, which are
tested by replay. The inventory audit of visible theorem references in hints
and templates returned no findings. The full generated course has 139 level
files, 44 worlds and an acyclic unlock graph. The `exfalso` tactic unlocks
in Lecture 24, before the problem set uses it.

[The native partial-proof check](check_real_analysis_hints.py) checks
that the opening idea and optional guidance are available, changes names in
nine submitted prefixes, compares the next hint to the renamed reference
step and submits that step. The cases cover the first lecture's final
exercise, rational representatives, Riemann sums, compactness, least
upper bounds, uniform convergence and the intermediate value theorem.
The same script checks two open goals and then one after the first branch
of the least-upper-bound proof. All eleven checks passed on packed content.
The independent [series and calculus checks](hhu-verbose-and-series-review-2026-12-24.md)
cover other active states and explain where earlier hints may reappear.
Native checks do not exercise browser rendering, WebAssembly memory or an
Android device.

## Catalog and replay results

The [validation record](hhu-catalog-validation-2026-12-24.json) lists each
level once, with source revisions, patch hashes, the translated entry
counts for each language and the partial-proof probes described above.
The native check uses the real proof API with the inventory for the level.
For every listed level it submitted an empty proof, which retained goals,
then `exact lean_offline_missing_name`, which failed, then the authored
proof, which completed without errors.

| Course | Worlds | Accepted proofs | Empty submissions with goals | Rejected proofs | Texts per non-English catalog |
| --- | ---: | ---: | ---: | ---: | ---: |
| Verbose Reintroduction to Proofs | 17 | 158 | 158 | 158 | 949 |
| Probability Game | 8 | 121 | 121 | 121 | 578 |
| Real Analysis, The Game | 44 | 139 | 139 | 139 | 914 |

The Probability replay used the Nix-built game. Verbose used a local pack
before the last inventory wording and hint changes, as detailed in the
[separate review](hhu-verbose-and-series-review-2026-12-24.md). Both
sessions replayed the first reference successfully after the other levels.
For Real Analysis a single native session checked every level in a local
pack of the patched sources, then completed the first reference again.
A second session independently checked the final 70 IDs in reverse order
and completed `RealAnalysisStory/9` again after its other 69 proofs.
All timings were influenced by concurrent builds and are omitted.

The final Real Analysis Nix build matched all 201 packaged Lean source
files, 139 level JSON files and the packed English template byte for byte
against that local build. The only metadata difference was in the world
introduction for Newton's calculation of pi. The clean Nix build removed
the last stale video thumbnail that remained in the incremental build.
All nine translations passed the complete check against the Nix template.
The packaged files contain the illustrations and no Keynote sources.

The original English text and nine translated catalogs cover German,
English, Spanish, French, Italian, Korean, Brazilian Portuguese, Russian,
Ukrainian and Chinese. All 27 translated catalogs passed
`tools/i18n_tool.py check --complete` with zero errors and zero warnings.
The checks include code and math blocks, interpolations, link targets,
heading levels, table shape and integer table data. No entry required an
empty fallback. Some texts are intentionally unchanged, such as a Lean
identifier or a phrase in the controlled-English proof language.

The [translation notes](../content/i18n/README.md) record the preparation
model. Review included the distinction between mathematical products and
consumer goods in Russian and Ukrainian, probability bounds and sampling,
nonzero denominators, convergence and displayed theorem names. A final
pass edited all 32 short Real Analysis prompts about error tolerances
and nonzero values in each of the nine translations, along with related
lecture passages. In particular the terminology for a permitted error
now distinguishes it from personal tolerance. Machine translation still
needs native-speaker review. A complete entry count
cannot establish that every explanation conveys the intended mathematics.
