# Review of the 0.9.1 work (2026-12-21)

Scope: everything from b9ae80a to c69eccb (0.9.1): the web edition, build and content tools,
the authored Game Theory and Bitcoin courses, six upstream games added in 0.7 to 0.8, and the
catalogs of all new games in nine languages. Many intermediate commits were superseded, so the
review read the end state, not each commit. Separate reviews by area (web, build tools,
Bitcoin, Game Theory, upstream games, European translations, ru/uk/ko/zh translations) found
the problems; every fix went through Astra 6.3 Ultra (Codex, reasoning "ultra") as a gate, and
was changed until approved. Most checks were source inspection, unit tests and, for catalogs,
`tools/i18n_tool.py`. Afterwards the catalog tests, the web tests and the content (every game)
were built with Nix, and the hints of the patched games were replayed with native Lean; nothing
was run in a browser or on a device.

## What changed

- **Retranslated catalogs.** Abstract Algebra, The Quantum Computing Game and Quantum Game had
  NLLB-200 drafts. Claude translated them anew from the English in context, with a glossary
  per language and the client's interface words; Astra reviewed every entry (124, 456 and
  1,369 corrections applied). Credits name the translator and the technical reviewer;
  native-speaker review is pending.
- **Authored courses.** Unclear English in Game Theory and Bitcoin was rewritten, the nine
  catalogs follow it with one term per concept, and Astra reviewed the changed translations
  (296 corrections).
- **Upstream games.** Five games have a `course-guidance.patch` (see IMPLEMENTATION.md,
  "Reviewed texts and hints of five games"). Pins: etjoa002/QIGame `7c8582a3`,
  tachyonicbytes/lean4quantum-game `7e648596` (source_dir `game`), PeterQJD/AbstractAlgebraGame
  `00482712`, tachyonicbytes/lean4physics-game `1bae85e5` (after `app-integration.patch`),
  artdol/MicroeconomicsGame (after `lean-4.36.patch`). A changed text is a new translation key;
  the nine languages were retranslated from the previous wording and reviewed (133 more
  corrections).
- **Catalog review fixes** in Physics, Heim–Kratzer and Microeconomics: consistent terms, the
  conditions of truth-value gaps, the menu of choice theory.
- **Tools and build.** Markdown tables translated row by row, Lake packages credited as the APK
  does, local courses pinned by their tracked files and checked whole, no `patches` for local
  courses, the cover option check. A heuristic to delete replaced covers was rejected (it could
  delete referenced images) and reverted.
- **Web.** Status codes for superseded and missing checks, the copied notice and stopped-check
  message in ten languages, CC BY attribution of Robo's images, the console path shared with
  the APK, strict client and glue patches, EIO and a permanently failed channel for library
  read errors, versioned content URLs built from each page's own manifest, request recording
  that covers workers and service workers.

## Hint replay

The five patched games and both authored courses were replayed through `Game.checkProof` with
native Lean on Nix-built content. At every unfinished prefix of the extracted reference steps,
the tool recorded the first goal's hints and tried single-line code spans beginning with a
recognized tactic, in order within each hint. Some reference steps contain entire branches.
Across the initial replay and the repeat after rebuilding Microeconomics and Physics, all 451
references completed. The automatic suggestion checks also produced false positives from bare
tactic names, omitted prerequisites and alternatives run in sequence.

The typewriter source shows that plain Enter submits the input and a failed command stays
there. Its newline shortcuts may be unavailable on a phone keyboard. In Lean 4.36, `classical`
alone, an unfinished `cases h with | intro … =>` and a lone `·` failed in the probes. The old
Choice 4 induction returned errors and no inner hints for the incomplete branches tested. The
revised commands were checked through the native proof API. No client, browser or device was
run. Fixes, each approved by Astra and verified on the rebuilt content: Microeconomics Choice 4
proves its induction with `revert hS`, `refine Finset.induction_on S ?_ ?_` and named `intro`s
under a hidden `open Classical`, with hints at each main decision, including both comparison
branches; Preference Basics 2 splits with `rcases` (introduced there; `cases` moved to level
4); the Physics hints give one-line `have … := by …` commands and put each Uniform Motion 4
bullet and its tactic on one line. Command-by-command checks confirmed Abstract Algebra
Tutorial 11, Microeconomics PB8's `rcases` path, and both branches of Abstract Algebra Inverse
Semigroup 8: the second branch shows the first branch's hints with `a` and `b` swapped, from
its opening hint through its last step.

## Decisions

- **No pruning of old library packs in this release.** Two designs (per-worker locks, then
  page-held Web Locks on every pack) were rejected: an unopened pack of another live bundle
  could be deleted, lock acquisition was not awaited, bfcache and freezing were not covered,
  and hundreds of locks per page were unmeasured. The cache may grow across releases on one
  origin; web/README.md says so. A future design: one shared origin-wide lock per active page,
  opportunistic exclusive cleanup before a page registers, measured in Chromium first.
- English corrections of upstream games go into patches, not into the catalogs' English, so
  that every language and the English agree.

## Open

- Unhinted reference prefixes remain, mostly routine steps after a hint that names the plan
  (Quantum Game 191, Abstract Algebra 72, Microeconomics 61, Quantum Computing 42, Physics 30).
  The authored courses have none. These counts use the extracted reference steps. Hints were
  checked through the proof API, with client verification still pending.
- Nix builds: the strict glue patches against the real `lean.js` (a GOT patch that used to be
  skipped silently would now apply or fail) and the patched client (TypeScript of `staticUrl`).
- Build the web notices (`web-credits`) with Nix.
- Chromium: request recording of workers, versioned image URLs after a service-worker restart,
  EIO paths with real OPFS.
- Native-speaker review of all retranslated catalogs and of the web heading "WebAssembly
  runtime and libraries" in nine languages.
- Suggestions not done: Microeconomics inventory categories ("Bottle", "Finset") are not
  translatable; forward pointers in Microeconomics conclusions; Korean "Anne의 오빠" in
  Heim–Kratzer guesses an age (남자 형제 is neutral).
