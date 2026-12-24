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

For every packaged module the statement check used
`tools/diff_check.py` to extract the declaration up to `:= by`. All 138
upstream game statements match after removing comments and normalizing
whitespace. The remaining declaration, `IsOpen_of_Ball`, changed from a
plain lemma into a game statement with the same variables and conclusion.
In particular the radius can be any real number.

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
argument. They choose a cutoff for each row, take rational samples within
the prescribed error and apply two triangle estimates. The supplied
proofs split a positive error into thirds for the Cauchy condition and
halves for convergence. This formalization assumes the complete real
model. Lecture 17 establishes convergence of the given series without evaluating its sum.
For Lecture 19 the proof draws on Meta Platforms, Inc. and affiliates'
Apache-2.0 [ATLAS theorem](https://github.com/Deicyde/atlas-lean/blob/035e1808ca0c8983682b74153a02628d616d77ce/MathlibExt/Analysis/Series/RiemannRearrangement.lean).
Its proof and the estimates for Lecture 23 are compiled in imported modules
so that opening an exercise does not re-elaborate the long imported proofs.
The [series review](hhu-verbose-and-series-review-2026-12-24.md)
documents the source and adaptation.

Lecture 22, level 3 defines `RiemannSum` using equal widths and the right
endpoint of each subinterval. Its `HasIntegral f a b I` means convergence
of that particular sequence of sums to `I`. This agrees with the usual
integral for continuous functions. For a general function, convergence
of this one sequence does not guarantee convergence for arbitrary tagged
partitions. For instance, on [0, 1] all these endpoints are rational, so
the indicator of the rationals gives 1 for every positive subdivision
count. Using irrational tags instead gives 0. The course keeps these
definitions unchanged and explains the distinction in all ten languages.

In Lecture 25, level 1 students first choose a tolerance for a uniform
bound on every Riemann sum. They handle the empty mesh separately, then
use the same mesh to compare the integrals of two approximants. Four
quarter-sized errors prove the Cauchy condition. Once the integrals have
a limit, three smaller errors identify it with the limit of the sums
of the limiting function. The imported estimates bound a single mesh
and combine numerical inequalities. The learner still chooses cutoffs,
proves the Cauchy condition and constructs the limiting integral.

Two sign estimates in `Game.SignEstimates` support the final intermediate
value proof. Continuity rules out a negative value at the supremum by
producing a larger point with negative value. A positive value would
give a smaller upper bound. Students still define the set, construct its
supremum, derive both contradictions, and exclude the interval endpoints.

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

The revised Analysis course has 194 modules in its import closure.
The scan removed nested comments, line comments and string literals and
found no admitted proofs or axiom declarations in that code. Lean's
axiom reports for the 67 named game theorems and 16 auxiliary theorems
mention only `propext`, `Classical.choice` and `Quot.sound`. Anonymous
statements are tested by replay. The inventory audit of visible theorem references in hints
and templates returned no findings. The full generated course has 139 level
files, 44 worlds and an acyclic unlock graph. The `exfalso` tactic unlocks
in Lecture 24, before the problem set uses it.

[The native partial-proof check](check_real_analysis_hints.py) checks
that the opening idea and optional guidance are available, changes names in
33 submitted prefixes, compares the next hint to the renamed reference
step and submits that step. The cases cover the first lecture's final
exercise, rational representatives, Riemann sums, compactness, least
upper bounds, uniform convergence and the intermediate value theorem.
Four checks around the two common cutoffs in Lecture 25 require exactly
one optional next command. With a plain `let`, GameServer could also
offer a later prompt too early, using an unrelated bound in place of the
new name. Naming the equality with `set … with …` distinguishes the two
contexts. The script also checks two open goals and then one after the
first branch of the least-upper-bound proof. All 35 checks passed on packed content.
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
| Real Analysis, The Game | 44 | 139 | 139 | 139 | 936 |

The table describes the Nix-built games. Each native session replayed
its first reference successfully after all the other levels. For Real
Analysis the final 139-level session included all seven revisions
prompted by the browser checks below. A separate session verified those
seven references and revisited Lecture 15. The other 132 reference
scripts still match the original baseline.

Before the browser revisions, a local build also passed every Analysis
level and a revisit. A second session independently checked the last
70 IDs in reverse order and completed `RealAnalysisStory/9` again after
its other 69 proofs.

Of the 139 revised inventories, 114 gained access to at least one
of 23 new or earlier rules. No previously available rule was lost.

The first Real Analysis Nix build matched all 201 packaged Lean source
files, 139 level JSON files and the packed English template byte for byte
against that local build. The only metadata difference was in the world
introduction for Newton's calculation of pi. The clean Nix build removed
the last stale video thumbnail that remained in the incremental build.
For the revised course, the clean Nix build again matched the local
source of all 139 exercises. Its English template differs only in the
project name in the header. Regenerating the entire game propagated the
earlier theorem unlocks through the later inventories. The counts above
refer to this full build. All nine translations passed the complete
check against the Nix template. The packaged files contain the
illustrations and no Keynote sources.

## Browser findings and revisions

The first WebAssembly runs exposed two issues that native Lean missed.
For Lecture 15 and the intermediate value theorem in Lecture 25, even
opening the level exhausted the browser's stack while checking the
source. Removing all hints failed to fix the issue. The estimates
described above now live in the imported modules
`Game.RationalCompletion` and `Game.SignEstimates`. The student still
constructs the central objects and carries out the main argument.

Several long optional hints in Lectures 23–25 also exhausted the stack.
For the two affected Lecture 23 problems the same browser could open
the levels, reject bad input and complete the original proofs when the
hints were omitted. Splitting the repeated distance calculations into
smaller steps lets the hint text refer to fewer local names at a time.
The triangle inequality `abs_sub_le` now appears in the inventory when
students first use it to compare Riemann sums. The same review identified
an unusually long suggested command in problem set 4. That problem now
bounds the even and odd terms separately before combining the bounds.

For the 43-command uniform integration proof in Lecture 25, a diagnostic
copy without hints opened and completed the reference twice. With all
51 hints the same sequence could exhaust the WebAssembly stack during
source elaboration. The scoped elaborator in `Game.CompactHints` visits
the sample proof's steps in order with Lean's standard `evalTactic`.
It avoids the nested incremental editor snapshots used by
[`evalSepTactics` in Lean 4.36](https://github.com/leanprover/lean4/blob/v4.36.0/src/Lean/Elab/Tactic/BuiltinTactic.lean)
under Apache-2.0. Only this lesson enables the iterator, and sequences
without authored `Hint` commands use the usual elaborator.

The scoped hint elaborator adapts the pinned GameServer's
[`Hint.lean`](https://github.com/hhu-adam/GameServer/blob/8d7bd73afb67c560c277570e3f513a4a354a00e4/GameApi/Tactic/Hint.lean)
under GPL-3.0-only. It binds only identifiers present in the message.
In the two most demanding lessons, a direct path constructs simple
literal and variable fragments from the same context positions. The
[comparison test](CompactHintsEquivalence.lean) exercises visible,
optional and strict hints with renamed, repeated and shadowed binders,
an extra hypothesis, and two branches. It checks ordinary behavior
after the scope closes and verifies that learner sequences bypass the
sample iterator. The [sample proof comparison](compare_real_analysis_sample.py)
runs the actual integration lesson both ways. It compares the theorem
type and proof term, all hint expressions and abstract goals, and their
ordered text and strictness and visibility flags. This is a check of the
specific exercise with its 51 hints.

## Browser coverage

The [browser record](hhu-catalog-browser-2026-12-24.json) separates
the original run, diagnostic variants, actual learner interactions and
the final Nix game. The same source file can appear in several runs.
The tests used Chromium and the offline WebAssembly worker on an English
desktop layout. Android devices and other browser engines were outside
the scope of these checks.

For Probability the first and last level in all eight worlds completed
in one session. The first in each retained a goal on empty input and
rejected a wrong command. The opening reference completed again on
revisit. Two Boolean lessons checked the rendered truth tables. Along
with the discrete and hypergeometric lessons the UI tests covered 15
learner commands, 17 separately revealed hints and saved progress on
revisit. The Nix rebuild after the Verbose change retained identical
contents for all 675 Probability game files and its English template.
Between the tested and final web bundles, all 95 Probability packs, the
game's static files, library index and engine matched. The credits
metadata changed.

For Analysis the first session retained six early reference results
when the run switched to new and changed exercises. A separate run
completed eleven more exercises but failed on five others before the
browser revisions. These earlier results check the lesson sources in
their earlier package contexts. The later tests focus on the seven
lessons revised during the browser investigation.

All seven revised references completed in the clean Nix game. For the
first selected exercise in each of five worlds, the test also opened
the goal and rejected an incorrect proof. It then completed the first
exercise again. Across the original and revised runs this gives 24
distinct accepted Analysis references, including all 16 former
admissions and the newly playable open-ball exercise. This is a subset
of the 139 levels. The separate UI test on the clean game completed
five paths, submitted 46 commands and individually opened 49 hints.
The saved hints and completed proof reappeared on revisit. Both tests
used only local requests. The final bundle matched the test slice's
engine, runtime, game configuration apart from credits, pack files,
library index for this game, static game content, client assets,
bootstrap files and version identifiers. The 17 other references
tested in earlier sessions retain the same Lean sources. Their inventory
metadata changed.

The two clean-game browser sessions ran concurrently. The reference
session took 759.2 seconds and the learner UI session took 822.7 seconds.
Sampling began while each session was working on its fourth exercise.
Thirteen memory samples from the reference session ranged from 4.79 to
8.82 GiB. Fifteen UI samples ranged from 1.55 to 4.76 GiB. Both ranges
use the same proportional memory measure described below. The largest
reference sample was recorded after the seventh completion.

The uniform integration exercise also ran from beginning to end in the
desktop UI. A learner using different names for limits, witnesses and
bounds submitted 43 commands and opened 44 optional hints one at a time.
After completing a second exercise the test reopened the saved proof
and verified the saved hints. This run used the final proof source in
a local game pack before the explanation of `set` was expanded in the
inventory. The full build adds four earlier alternating-sequence
estimates to this level's inventory. Its 43 commands, complete Lean
source and all hint expressions match the tested revision. The network
recorder observed only local requests.

In a separate fresh desktop profile, opening the same lesson, checking
empty and incorrect input and accepting the reference took 157.8 seconds
from the first request. Including the revisit and test startup, that
run took 172.5 seconds. The two-lesson UI run took 898.1 seconds while
a Nix build was in progress. Twelve late samples taken between commands
32 and 43 measured 4.64–4.83 GiB of total proportional memory across the
dedicated Chromium process tree. Linux `smaps_rollup` includes browser
and page overhead. The samples do not measure the WebAssembly allocation
alone or establish a peak. These timings reflect the test machine and
its concurrent work.

## Translations

The original English text and nine translated catalogs cover German,
English, Spanish, French, Italian, Korean, Brazilian Portuguese, Russian,
Ukrainian and Chinese. All 27 translated catalogs passed
`tools/i18n_tool.py check --complete` with zero errors and zero warnings.
The checks include code and math blocks, interpolations, link targets,
heading levels, table shape and integer table data. No entry required an
empty fallback. Some texts are intentionally unchanged, such as a Lean
identifier or a phrase in the controlled-English proof language.

The [translation notes](../content/i18n/README.md) record the preparation
model. The [technical language review](hhu-translation-review-2026-12-24.md)
describes the additional work on the opening dialogue, technical
definitions and terminology. Seven app-level corrections in all ten
languages passed the content finalizer, including a worked example of
`set k := n + m with hk` with the resulting equality `hk : k = n + m`.
Review included the distinction between mathematical products and
consumer goods in Russian and Ukrainian, probability bounds and sampling,
nonzero denominators, convergence and displayed theorem names. A final
pass edited all 32 short Real Analysis prompts about error tolerances
and nonzero values in each of the nine translations, along with related
lecture passages. In particular the terminology for a permitted error
now distinguishes it from personal tolerance. Machine translation still
needs native-speaker review. A complete entry count
cannot establish that every explanation conveys the intended mathematics.
