# Lean Offline for Android — implementation plan

Companion to [PLAN.md](PLAN.md) (requirements and research). This file is the
engineering plan we execute against. Status: **M1 delivered for user testing (v0.1.0)**.

## Three additional university games (v0.7.0)

The shared `content/games.json` catalog now has fourteen games and 1,112 levels.
Abstract Algebra (46 levels) follows Linear Algebra in **University courses**;
Quantum Computing (74) and Quantum Game/QIGame (113) follow Vector Calculus.
Android and the desktop bundle both consume this grouping, ordering, source pins,
credits and static translations. `tools/catalog_test.py` checks unique membership
and matching Nix source pins.

The Quantum Computing repository keeps its Lake package in `game/`. Optional
`source_dir` metadata supports that layout in both build routes, source archives,
validation gates and license collection; repository-root notices are retained.
QIGame additionally builds its separate `Model` target, including its concrete
matrix and transfer/MPS checks. Those build-only validation modules do not enlarge
the playable Game import closure. Quantum Computing needs no Mathlib; Abstract
Algebra imports 208 Mathlib modules and QIGame imports 43.

The three games have 27 committed static catalogs: 14,508 entries across German,
Spanish, French, Italian, Korean, Brazilian Portuguese, Russian, Ukrainian and
Chinese. They were first NLLB-200 drafts; in 0.9.2 Claude translated all three anew
from the English in context, with a glossary per language, and Astra 6.3 Ultra
reviewed every catalog (its corrections are applied), plus code/math/markup
preservation checks. Credits name the translator and the technical reviewer;
native-speaker review remains pending.

`tools/replay_catalog.py` checks every authored reference using packed native Lean
and the real GameServer API. All 233 new levels passed, along with empty/invalid
proofs in each of their 23 worlds and returning to each game's first level.
The browser catalog harness can replay all levels of selected games while reusing
one engine instance per game. Its first/last-level sample passed all 46 references
across the 23 new worlds, including empty/invalid proofs in every world, with only
local network requests. All fourteen catalog tiles had the correct desktop layout
and group placement. Actual APK/web metadata matched for all fourteen games; the
1,108 JSON/source files of the three new games were byte-identical. Russian titles,
prose and NLLB-200/Codex credits were also checked in each new game. See
[the validation record](research/game-integration-validation-2026-12-20.json).
Android device validation requires an actual device;
native replay and the APK build do not establish device runtime equivalence.

Fresh-process Abstract Algebra TutorialWorld/1 measurements on Chromium 159 took
42.8 seconds with empty browser/library caches and 18.9 seconds with populated
caches. Sampled renderer RSS was 3.06 and 3.32 GiB respectively. These observations
were taken while separate browser validation continued; they are not isolated
performance guarantees or captured allocation peaks. The raw cold/cached reports
are saved under `research/abstract-algebra-browser-memory*-2026-12-20.json`.
Caching improves startup time; it does not remove Lean's import cost or make all
courses small in RAM.

The dated research inventory preserves both search exports, all 818 unique search
matches and a separately followed canonical parent. Its 137 ranked entries
distinguish 67 courses, five special formats, eight prototypes and 57 variants.
The search export is incomplete, so this is a curated catalog, not a claim that
every public Lean game has been found.

## Guiding decisions

1. **Reuse the upstream Lean4Game client unchanged where possible.** The React
   client (lean4game `v4.36.0`) already implements the game UI, the save-file
   import/export format, and the full multilingual UI (i18next) plus per-game
   translations (`.i18n/<lang>/Game.json`). Running it inside an Android WebView
   gives upstream-identical behaviour, translations, and save compatibility.
2. **Replace only the Node server.** In lean4game `v4.36.0` the Node server is a thin
   layer: static game data (`.lake/gamedata/*.json`, images, `.i18n`) plus a small
   Lean API (`/api/lean/start`, `/check`, `/keepalive`, `/stop`, `/instances/:id`).
   Proof checking writes a virtual Lean document (`import GameServer` + level source
   + `Runner …`), waits for diagnostics, and calls the `Game.checkProof` RPC on a
   stock `lean --server`. We port this logic (~500 lines of TypeScript:
   `server/src/lean/{leanInstances,openDocuments,proofCheck}.ts`, `gameData.ts`,
   the routes in `index.ts`) to Kotlin, keeping semantics (one active check per
   instance, newer check supersedes the queued one → 409, timeout → 504,
   `MAX_OPEN_DOCS = 1`, `dependencyBuildMode: "never"`).
3. **Native Lean engine, cross-compiled for Android with the NDK.** Stock
   `lean --server` (Lean `v4.36.0`) built for `aarch64-linux-android`, based on the
   approach of [lean4-android](https://github.com/saviorand/lean4-android): a host
   Lean of the same tag drives a cross-compiled stage1. Differences from that
   project: Linux x86_64 host; keep default symbol visibility and ship
   `libleanshared.so` (the IR interpreter resolves compiled code via `dlsym`, so
   hidden symbols would silently force interpretation or break `@[extern]`).
   No game-specific executable is required: GameServer/Mathlib code runs from
   `.olean` files exactly as under `lake serve`.
4. **No sockets.** Static client files and `GET /api/*` are served through
   `WebViewAssetLoader`/`shouldInterceptRequest` on the stable origin
   `https://appassets.androidplatform.net` (so `localStorage` progress survives
   restarts). Non-GET API calls (POST bodies are invisible to
   `shouldInterceptRequest`) go through a `fetch` shim injected at document start
   that forwards to a bridge registered with `WebViewCompat.addWebMessageListener`
   restricted to the app-local origin (no `addJavascriptInterface`, no bridge for any
   other origin). Nothing listens on a port.
5. **Everything ships in the APK.** Oleans, level sources, game data, images,
   translations and the client are APK assets, extracted once (with progress UI)
   into persistent app storage, versioned by a content hash. Executables and shared
   libraries ship as `jniLibs` (`liblean.so` = the `lean` executable) with legacy
   packaging so they are extracted to `nativeLibraryDir`, the only place an
   app targeting API ≥ 29 may `exec` from.

## Architecture (M1)

```
MainActivity (Compose)        GameActivity (WebView, lean4game client)
  game catalog, language,       │ GET  /api/data|i18n|games|config → ApiRouter (intercept)
  content preparation           │ POST /api/lean/*  → fetch shim → JS bridge → ApiRouter
                                │ <input type=file> → SAF open;  blob download → SAF create
                                ▼
                         LeanService (Kotlin)
                           instances, check queue, timeouts
                           LSP JSON-RPC over stdio
                                ▼
            nativeLibraryDir/liblean.so --server   (env LEAN_PATH, cwd without lakefile)
                 └─ spawns its own `--worker` processes (via its own exe path)
            filesDir/content/<hash>/{lean-lib, games/<owner>/<game>/{Game/**.lean,
                                     .lake/gamedata, .i18n}}
```

Runtime environment for the engine: `LEAN_PATH` = core oleans + every package
`lib/lean` dir of the game closure; working directory contains no `lakefile`, so
the file worker uses `LEAN_PATH` instead of `lake setup-file`; no network access is
attempted by any component.

## Android-specific risks and mitigations

| Risk | Mitigation / check |
|---|---|
| Bionic heap pointer tagging aborts Lean (`allowNativeHeapPointerTagging`) — the manifest flag applies to the app process, not necessarily to exec'd children | Disable tagging inside the engine at startup (`preinit_array` hook calling `mallopt(M_BIONIC_SET_HEAP_TAGGING_LEVEL, M_HEAP_TAGGING_LEVEL_NONE)`), plus the manifest flag; verify on a real Android 14 arm64 userspace. |
| W^X: no exec from app data | Executables only in `nativeLibraryDir` (`useLegacyPackaging = true`). |
| `.olean` header/githash mismatch | Engine and oleans built from the same Lean tag commit. |
| 16 KB page-size devices | Link everything with `-z max-page-size=16384`; check the alignment of **every** shipped ELF file in the packaging script. |
| Worker spawning (**unverified hypothesis**) | `lean --server` re-execs `IO.appPath`, expected to resolve to `liblean.so` in `nativeLibraryDir`. Must be shown on Android arm64 with the installed, signed APK; the tagging hook must be active in both server and worker. |
| Lake-less environment (**unverified hypothesis**) | No `lake` binary next to the engine ⇒ `setupFile` returns `noLakefile` and the worker uses `LEAN_PATH`. Compare the module paths/options `lake setup-file` would supply for an NNG level and compare check results with an upstream `lake serve` run on the build host. |
| Artifact completeness (**unverified**) | Do not assume `.olean` alone suffices: inventory and ship every artifact `lake` produces that a worker reads (`.olean*`, `.ir`, …), matched by package revision, plus level sources and `.lake/gamedata`. Prove with an actual import + tactic + `Game.checkProof` run on arm64. |
| Memory (Mathlib-scale imports) | Measure RSS of a worker for NNG4 levels; single instance, one open document. |
| APK size | Ship only the import closure of each game; compress assets; measure. |

## Validation gates

1. **Engine gate (early, before UI work is relied on):** inside a real Android arm64
   userspace, from the installed signed APK (minimal harness activity): `lean
   --version`, `#eval`, `--server` handshake + worker spawn, then the **actual NNG
   environment**: `Game.checkProof` accepts a valid proof, rejects an invalid one,
   and returns goals and hints. Results compared with the same check run by
   upstream `lake serve` on the build host.
2. **APK gate:** install the APK, open NNG4 Tutorial level 1, submit `rfl` →
   completion; wrong tactic → error and goal shown; hints shown; switch UI language
   and see game text translated; export a save through the document picker and
   re-import it through the WebView file chooser.
3. **Offline:** first launch with networking unavailable; WebView requests to
   non-app origins are blocked and logged.
4. **Delivery:** the APK download URL is fetched successfully from a different
   machine before it is given to the user.

## M1 results (v0.1.0)

Verified on an Android 14 arm64 userspace with the installed, signed APK:

- First launch extracts 442 MB of bundles into 2.1 GB of library files in ~10 s.
- The upstream lean4game v4.36.0 client runs unchanged; UI language switching and
  NNG4's German translation verified.
- Engine gate passed: Tutorial L1 `rfl` completes with goal and hint (2.2 s for the
  first check, ~0.2 s afterwards); L2 `rw [h]` leaves the expected goal; `exact foo`
  reports `Unknown identifier`; Addition L1 induction proof completes. On the build
  host, Lake-less checks gave byte-identical `Game.checkProof` results to `lake serve`.
- Typing a tactic in the UI and executing it completes the level.
- Save export → import through the system document pickers restores identical progress.
- Memory: proof worker ~130 MB anonymous; the 2 GB of `.olean` files are mapped
  read-only (reclaimable).

Fixes found during the engine gate: bionic heap pointer tagging must be disabled
after libc initialization (constructor in `libleanshared`), the engine must use GMP
(the `.olean` header records the bignum encoding), and Android has no
`/etc/localtime` (`TZ` points at a bundled UTC zone file).

Known follow-ups: a timed-out check's late cleanup could race a newer check
(isolate or restart the worker on timeout); the landing page still says
"Lean Game Server"; WebView remote debugging is enabled in test builds.

## Reduced library environment (v0.2.0)

Where the size went (v0.1.1, unpacked / zstd-19): core `.olean.private` 1326 / 285 MB,
`.ir` 366 / 57 MB, `.olean` 330 / 69 MB, `.olean.server` 32 / 5 MB. Lean 4.36 maps all
three `.olean` parts of every `module` file and, because the check document is not a
`module`, takes the private part (every proof, private declaration and compiler record).

`content/slim_oleans.lean` rewrites each library module (not the game's own modules) so
that its private part is a stub aliasing the server part: the check document then gets
the exported declarations plus server-level extension data. No Lean patch is involved;
`.olean`/`.olean.server` come out byte-identical. This is a reduced environment, not
the official server's: a player proof that needs a private lemma or the body of a
definition that is not exposed may behave differently. Each game is therefore gated by:

- `tools/diff_check.py`: every level, run on the stock and the packaged library, with
  the reference solution (also with hovers), half of it, a wrong proof and
  `simp`/`decide`/`omega`/`rfl`/`trivial`; full `Game.checkProof` results must be
  identical, every reference solution must complete, and no check may error.
  NNG4: 79 levels, 0 differences.
- `content/check_ir_refs.lean`: every function called from interpreted code resolves
  to an IR declaration (NNG4: 34,953 callees, none missing).

`.ir` files stay: without them the compiler cannot compile code that inlines library
functions (`Unknown constant _private...Array.mapMUnsafe.map`) and every check fails.

(v0.4.0 replaced the stub. The server part exports library theorems and the definitions
that are not exposed as axioms, and the game server checks its inventory only for
theorems. So v0.2.0 to v0.3.0 let players use library theorems that a level does not
allow. See "Library environment" in the v0.4.0 section.)

Measured on the arm64 rig: APK 503 → 208 MB; installed 2.8 → 1.2 GB (839 MB library);
first-launch unpacking 8 → 4 s; first check 2.2 → 1.6 s; file-backed memory of the
proof worker 2 GB → 0.86 GB. Upgrading from v0.1.1 keeps progress and deletes the old
library.

Related work: lean-optimizations (Lean 4.33 patch that loads private and IR parts on
demand; lowers memory, not storage) and lean4-wasm-in-browser (Lean in WebAssembly;
ships its core library without private parts; its NNG port checks proofs with `Init`
only and handles hints outside Lean).

Further size options, not done: strip IR bodies of natively compiled core functions
(the interpreter calls the native code; needs native-symbol verification, ~50 MB of
the APK); `-Os`/LTO for `libleanshared` (54 MB compressed); narrowing GameServer's
`import Lean`; xz instead of zstd (−11%, slower unpacking).

## Several games, libraries installed per game (v0.3.0)

Games are listed in `content/games.json`, pinned to upstream commits, and built with the
versions of their own `lake-manifest.json` (`content/build_game.py`: clone, `lake exe cache
get`, `lake build`, `pack_game.py`; no `lake update`). v0.3.0 has NNG4 and Robo. Robo is
taken from its authors' branch `main-for-leangame3`, their port to Lean v4.36 and the
v4.36 game server. That port changed levels: Mathlib v4.36 made `Set` a structure, so
Cantor's old level 10 became levels 10 and 11, and Quantus level 9 got new hints. Saves
from the official server's Lean v4.35 Robo may therefore not line up in world Cantor.

Lean finds a package through the first search-path root that contains it, so a package
cannot be spread over several roots. `make_bundles.py` splits each package by the set of
games that use each file (from `OUT/closures/`, written by `pack_game.py`). All bundles of a
package extract into the package's one directory; a module's files share a bundle.
Bundles needed by every game, and every game's data, are installed on first launch; the
rest when a game is first opened (Robo: 122 MB → 613 MB, about 3 s on the test rig).

`ContentStore` installs a bundle by:
1. extracting it to `lib/.staging/`;
2. checking the asset's SHA-256 and the file count;
3. writing a journal of the destination paths;
4. moving the files into place;
5. writing the bundle record, then deleting the journal.

There is one `ContentStore` per process. Recovery and every install run on its single
installer thread, recovery first and once per process. A recreated activity attaches to that
work rather than starting its own, and callbacks posted to a destroyed activity are dropped.

`recover()`:
- keeps a journal's files when the bundle record of the same contents exists (the install
  had finished);
- otherwise invalidates any record, deletes the journal's files, then the journal;
- deletes the files of bundles that are gone or changed;
- deletes the v0.1/v0.2 layout.

Every step can be redone after another interruption.

The progress screen ("Preparing the Lean libraries…") shows as soon as there is something to
unpack, and also when preparing takes longer than 0.3 s with nothing unpacked yet. That is
mostly recovery deleting the files of bundles that an update changed: thousands of files,
seconds on an old phone, which showed a blank white screen. While it deletes, the screen
says "Removing the libraries of the previous version…" with a moving bar.
`tools/start_screen_test.py OLD.apk NEW.apk` checks it on the rig, with the deletion slowed
down by a test hook (`duringRemoval`).

Opening a game prefetches its bundles. `start` returns at once with phase `loading`, which
the client shows as "Loading the libraries of the game…". The process is spawned under the
lifecycle lock, and only if the instance is still current. Checks wait for installation and
the LSP before their 120 s timeout starts. A failed installation returns 507/500, and a
native dialog offers Retry.

Gates:
- `tools/run_gates.py` installs the bundles as the app does (`install_emulate.py`). For each
  game it runs `check_ir_refs` and `diff_check` against Lake's own build of the game, with no
  fallback to stock libraries. Hint `varNames` lists are compared as sets: their order
  follows Lean's internal variable ids, which shift with the reduced library, and the client
  only looks names up.
- `tools/multigame_test.py` on the arm64 rig covers:
  - a fresh install;
  - Robo's lazy install (phases, checks, UI solve, five languages, images);
  - Robo → NNG → Robo switching while installing;
  - prefetch and start at the same time;
  - the app killed while files are moved into place;
  - that kill followed by an upgrade to an APK with changed bundles;
  - killed after a record is written but before its journal is deleted;
  - killed again while recovery rolls an interrupted bundle back;
  - the activity recreated, in the same process, during the first-launch install and during
    Robo's install.
  The windows are hit exactly through pauses that test builds read from a root-written
  `files/test-hooks.json`.
  - insufficient storage (dialog, NNG still works, Retry after freeing space).
- `upgrade_test.py` checks the upgrade from v0.2.0; save round trips run for both games.

Sizes: APK 356 MB. Installed after first launch: about 1.4 GB with the APK; plus 613 MB
once Robo is opened.

## The Lean v4.36 game catalog (v0.4.0)

v0.4.0 has eleven games with 879 levels: every lean4game game found on Lean v4.36 and
the v4.36 game server whose levels can all be completed (Real Analysis is left out,
below). They include seven of the eight games featured by the upstream server
(`server/config.json` of lean4game), and the landing page lists them in that order (since
changed, see "The order of the games").

| Game | Source (pinned in `content/games.json`) | Levels | Languages |
|---|---|---|---|
| Natural Number Game (`leanprover-community/NNG4`) | main | 79 | de, en, fr, it, ko, pt-BR, ru, uk, zh |
| Robo (`hhu-adam/Robo`) | branch `main-for-leangame3` | 157 | de, en, es, ru, zh |
| Set Theory Game (`djvelleman/STG4`) | main | 51 | en, es, ru |
| A Lean Intro to Logic (`Trequetrum/lean4game-logic`) | PR #28 | 88 | en |
| Reintroduction to Proofs (`emilyriehl/ReintroductionToProofs`) | main | 158 | en, ru |
| Knights and Knaves (`JadAbouHawili/KnightsAndKnaves-Lean4Game`) | PR #16 | 59 | en |
| Linear Algebra Game (`ZRTMRH/LinearAlgebraGame`) | PR #34 | 43 | en |
| Number Theory Game (`k88-b/NumberTheoryGame`) | main | 64 | en, ru |
| Introduction to Program Verification (`GitHubAvailable/ProgramVerificationGame`) | PR #1 | 48 | en, zh |
| Hilbert Geometry Game (`mmasdeu/geometry`) | PR #3 | 36 | en |
| Vector Calculus in Lean (`andrewpringle/LEAN-Server-Vector-Calculus-Game`) | main | 96 | en |

- The lean4game maintainers ported the official server's games to v4.36 in pull requests
  to each game. Seven of these were still open when pinned. `games.json` pins their head
  commits, and `build_game.py` fetches a commit by its `ref` when no branch contains it.
  Number Theory's and Reintroduction's were merged since, and the app pins `main` for them.
  The save identity stays the upstream `owner/repo`. Saves from the official server (still
  Lean v4.35 versions of these games) or from the eventually merged versions may not line
  up where levels changed.
- Vector Calculus is a community game outside the official catalog. It uses GameServer
  `d35ca713145f`, NNG `3869431d71e8`, STG4 `5a20d428de38`, and every other game
  `8d7bd73afb67`. All Mathlib games share one Mathlib (`fc4f59e577fe`), so their libraries
  overlap in bundles.
- Not included:
  - Real Analysis, The Game (open PR #131). [A later offline edition](research/hhu-catalog-2026-12-24.md)
    fixes these issues locally. At the time of v0.4.0, in 25
    levels the author's solution uses tactics or theorems the level does not allow. In 4
    levels the intended `push_neg` is deprecated in this Mathlib: its warning keeps the
    level from completing. L24Pset level 2 ("Open Balls are Open") has no `Statement`, on
    the game's main branch too, so the server cannot build a check for it (HTTP 500).
  - RiemannGame (a mock-up, not a playable game).
  - GameSkeleton and the repositories that are unchanged copies of it (LeanGameTest,
    lean-bit-manipulation-game).
  - Games still on Lean v4.35 or older with no port.
- In thirteen levels the upstream solution does not complete on the stock server, for a
  player who completed the levels before, but the level can be solved with what it allows.
  `tools/level_fixtures.json` has a solution checked on stock for each, with the reason:
  - Knights and Knaves DSL_Knights_Knaves/4 and SetTheory_Knights_Knaves/4: the v4.36
    game server takes the word `or` in a proof for a tactic name ("The tactic 'or' is not
    available in this game!"), so writing `A or B` there fails; `A ∨ B` works.
  - Knights and Knaves SetTheory_Knights_Knaves/9 and /10: the solution uses `rcases`,
    which the level does not allow; `cases … with` works.
  - Knights and Knaves KnightsAndKnaves2/8: the solution has `#check` lines, one naming
    `iff_true`, which the level does not allow.
  - Knights and Knaves DSL_Knights_Knaves/10: the solution uses `not_false`, which the
    next level introduces; `fun f => f` proves `¬False` too.
  - Reintroduction NaturalNumbersWorld/10: `pred_comp_succ` in `rw [pred_comp_succ]` does
    not resolve there (the theorem is `ReintroductionToProofs.Nat.pred_comp_succ`). In v0.4.0
    this was described as "no longer changes the goal": Lean lost the error, see "Errors Lean
    did not report" below.
  - Linear Algebra InnerProductWorld/3, /5, /6, /7: the solutions use theorems the game
    does not make available (`inner_smul_right_v`, `inner_add_right_v`, `left_smul_ortho`,
    `ortho_swap`, the class field `InnerProductSpace_v.inner_smul_left`), and /6 ends with
    `grind`, marked TODO in the port. The level's `inner_smul_left` and `inner_conj_symm`
    give the same steps.
  - Linear Algebra LinearIndependenceSpanWorld/7 and /9: `union_subset` and
    `subset_insert` also resolve to their `Finset` versions, which are not available;
    `Set.union_subset` and `Set.subset_insert` work.

### Library environment

v0.2.0 to v0.3.0 used the server part of each library module as its private part (see
v0.2.0). The server part exports library theorems, and definitions that are not exposed,
as axioms, and it has no private declarations. With `import Mathlib`:

| Constant kind | Stock | v0.2–v0.3 |
|---|---|---|
| theorem | 553,320 | 33,792 |
| axiom | 12 | 463,914 |
| definition | 225,619 | 144,638 |
| total | 807,065 | 667,064 |

The game server checks a name in a proof against the level's inventory only when the
name is a theorem in the environment (`GameServer/Runner.lean`). So v0.2.0 to v0.3.0
accepted library theorems a level does not allow, where the official server refuses
them. Example: Robo with any Mathlib theorem not in the level's inventory. Saves made
with those versions are kept, but a level completed there may have used such a
theorem. `unfold`, `rw` and `simp` with a library definition that is not exposed also
failed (`Nat.gcd`, `Array.appendList`).

Since v0.4.0, `content/slim_oleans.lean` builds the private part from the real one:
- Every declaration is kept with its kind, universe parameters, type and value. This
  includes definition bodies and private declarations.
- Proofs of theorems are replaced by `sorryAx T false`.
- The extension entries are those of the private part, except nine extensions that only
  code generation reads. These are listed and justified in the file, and keep their
  server-level entries.

This is still not the official server's environment, and not one for auditing proofs:
the library's theorems are there without their proofs. Sizes of the private parts:
- core: 1395 MB stock → 259 MB (33 MB with the old stub; 66 MB zstd);
- Mathlib: 3771 → 379 MB (108 MB with the old stub; 96 MB zstd).

`content/check_env.lean`, run by `run_gates.py` for every game, imports `Game` and
`GameServer` from the stock and from the installed tree. It normalizes every module's
data as slim_oleans does and requires the two to be byte-identical: every declaration
with all its fields, and every extension entry. On STG4 all 3,155 modules match. The
old stub differs in 2,803 of them.

### Gates

`tools/run_gates.py` runs three checks for every game, on the installed bundles:
- `check_ir_refs`;
- `check_env`;
- `diff_check`, which compares every level against Lake's own build of the game.

Checks send the inventory of a player who completed the levels before. The client sends
the names of the new items of every level its player completed; for that player these
are the level's unlocked items. The game server reads the inventory only for locked items
and for words that are not a tactic of the level: Reintroduction writes `Prop`, a
definition of the game, in proofs, which an empty inventory refuses. Until v0.3.0 the
checks sent the whole game's inventory, which unlocked everything.

`diff_check` cases:
- Every level: the reference solution (also with hovers), half of it, a wrong proof, and
  `simp`/`decide`/`omega`/`rfl`/`trivial`.
- Inventory probes in every level, each on its own, using `have := @T`:
  - a core theorem (`Nat.le_refl`);
  - a Mathlib theorem (`_root_.le_refl`);
  - the level's first locked theorem;
  - its first disabled theorem.

  For the last two, only names that are theorems in the stock environment and exist at
  the level count. check_env lists every declaration with its kind and module, and every
  module's imports. The game server checks only theorems, and some tiles are constructors
  such as `Exists.intro`. A game theorem that a later level states does not exist yet: in
  Reintroduction `@And.curry` then elaborates as field notation on `And`, with no
  message about the theorem. On stock each probe must get its inventory message, unless
  the level allows the theorem or the constant does not exist at that level (Mathlib's
  `le_refl` in a game without Mathlib). The summary counts the three outcomes per probe.
- The first level of every world also gets:
  - the core probe at difficulty 1 (warnings instead of errors);
  - `unfold Nat.gcd`, `rw [Nat.gcd]` and `simp only [Array.appendList]`;
  - `decide` and `native_decide` on `#[1, 2].all (· > 0)`.

  On STG4 the probes for theorems and definitions all differ between stock and the old
  stub; `decide` and `native_decide` do not.

Results are compared as canonical JSON. Two orders that do not depend on the libraries are
fixed first:
- **A step's diagnostics are sorted.** Lean's language server collects messages in the
  order their snapshot tasks finish. The game server's inventory message is logged by the
  `Runner` command, while the tactic's own error comes from the proof, which is elaborated
  in its own task. So either message can come first.
- **A hint's variable names are sorted.**

The gate fails when:
- any case differs between stock and installed. A differing case also runs again on both,
  one check at a time, and the report says whether the difference reproduces; it fails
  either way. There are no exceptions;
- any check errors;
- a reference does not complete;
- a level has no `Statement`;
- a probe misses its message.

A fixture replaces the reference of its level and the upstream reference still runs as
`ref-upstream`. Fixtures name the game's commit and the level's statement (name and
hash), and a mismatch fails.

The reference extractor:
- picks the level's `Statement` by its `statementName`, on comment-stripped source (Real
  Analysis Lecture14/1 has two `Statement`s, Robo Saturn/5 one in a block comment);
- blanks string literals, delimiters included, before looking for the end of the proof.
  An STG4 hint line starting with "theorem" ended two proofs early, and a Knights and
  Knaves hint's quote alone at column 0 ended others;
- accepts attributes before `Statement` (Geometry's `@[simp] Statement`);
- accepts proofs in braces (`by { … }`, Knights and Knaves).

Compared with v0.3.0's extractor, it changes 2 levels of STG4, 2 of Geometry and 57 of
Knights and Knaves, and none in the other games.

Results on the APK's bundles, all gates passed:
- check_env matches in every game (2,732 to 11,656 modules).
- 879 levels, 21,792 checks: no differences, no errors, no level without `Statement`, and
  no exceptions.
- Every reference completes, the thirteen fixtures included.
- Every probe gets its message. The core probe runs in all levels, the Mathlib probe in
  the nine games with Mathlib.

| Game | Levels | Checks | Locked (disabled) theorem probes |
|---|---|---|---|
| NNG | 79 | 1,858 | 12 (1) |
| Robo | 157 | 3,938 | 156 (3) |
| STG4 | 51 | 1,308 | 50 |
| Logic | 88 | 1,984 | — |
| Reintroduction | 158 | 3,944 | 149 (6) |
| Knights and Knaves | 59 | 1,476 | 59 |
| Linear Algebra | 43 | 1,096 | 43 |
| Number Theory | 64 | 1,612 | 56 |
| Program Verification | 48 | 1,196 | 48 |
| Geometry | 36 | 898 | 33 |
| Vector Calculus | 96 | 2,482 | 95 |

The other levels have no locked theorem that exists there; NNG's theorems are mostly the
statements of later levels. Logic's theorem tiles are all definitions
(`GameLogic.and_comm`), which the game server does not check, as on the official server.

The two full runs before diagnostics were sorted had three differences, about one in
29,000 checks. Each had the same messages in a step in another order:

| Case | Messages | Tree that gave the unusual order |
|---|---|---|
| Geometry TutorialWorld/2 `omega` | `omega`'s error, then "The tactic 'omega' is not available" | stock |
| Number Theory DivRules/1 core probe | "Unexpected syntax", then twice "… 'Nat.le_refl' is not available" | stock |
| Reintroduction ClassicalWorld/3 `rfl` | "You have not unlocked the tactic 'rfl' yet!", then `rfl`'s error | installed |

In the first two, the same check on the stock tree gave each order once: once in the
parallel run and once in the rerun. At that time a difference whose rerun agreed was
accepted as flaky, and these were reported as messages missing under load, which was
wrong. In 480 further runs of the Geometry check on stock (24 at a time, half with
`server.reportDelayMs=0`) the order did not change. `tools/diff_check_test.py` checks the
verdicts with a stubbed proof check, including that a difference which does not reproduce
still fails.

Also:
- `pack_game.py` writes `.i18n/config.json` also for games without translations.
- `make_bundles.py` names a bundle used by many games by their count and a hash, because
  file names are limited to 255 bytes.
- One `lake build` of Real Analysis was killed by the OOM killer at about 31 GB (two Lean
  processes). A rerun peaked at 3 GB; the cause was not found.

### Sizes

- APK: 941 MB (v0.3.0: 356 MB). It holds 55 bundles, 880 MB compressed.
- The 16 bundles installed at first launch are 278 MB → 1461 MB: Lean core (974 MB
  unpacked), a few small packages all games use, and each game's own bundle (levels,
  documentation, translations and the game's own modules; 433 MB together, 170 MB of it
  Reintroduction's).
- The 39 other bundles are 602 MB → 2709 MB. Each is installed when the first game that
  needs it is opened. What opening a game first installs, compressed → unpacked (games
  share bundles, so these do not add up):

  | Game | Bundles installed on first opening |
  |---|---|
  | NNG | 7 MB → 39 MB |
  | Reintroduction | 4 MB → 20 MB |
  | STG4 | 46 MB → 254 MB |
  | Knights and Knaves | 69 MB → 361 MB |
  | Robo | 158 MB → 757 MB |
  | Vector Calculus | 214 MB → 998 MB |
  | Logic, Number Theory, Geometry | 250 MB → 1183 MB each |
  | Program Verification | 251 MB → 1189 MB |
  | Linear Algebra | 593 MB → 2664 MB (1335 MB used by no other game) |

- On the test device: libraries take 1464 MB after first launch and 4140 MB with every game
  opened. With `base.apk` (898 MB) and the extracted native libraries (175 MB), the app
  takes about 2.5 GB after first launch and 5.2 GB with every game.

Moving the games' own modules into the bundles installed on first opening would cut
about 400 MB from first launch; not done.

### Device tests (`multigame_test.py`)

- `upgrade-full` from v0.3.0, with NNG progress and the libraries of both its games
  installed:
  - progress is kept;
  - every bundle record is a bundle of the new APK;
  - Robo refuses a library theorem its level does not allow;
  - every game's first level completes.
- `all-games`, for each game:
  - lazy install;
  - the first level's reference completes;
  - a wrong proof and a library theorem the level does not allow are refused;
  - the page renders in every language of the game, translated.
- `world-map`, for each game, as a new player on a phone sees it:
  - the game's introduction covers the map until its Start button is tapped;
  - the map then shows one world per world of the game and one line per dependency, top-down;
  - every world and level is inside the drawing, and worlds are at least 200 units apart;
  - level 1 of the first world opens the world's introduction, whose Start button opens
    level 1.
- The regressions of v0.3.0: fresh, robo, switch, concurrent, interrupt, storage,
  record-kill, rollback-kill and recreate.
- `upgrade-interrupted` from v0.3.0. It now checks that every bundle record after recovery
  is a bundle of the new APK with the same SHA-256. The old check expected Robo's game
  bundle to change, which held only for the modified test APK.
- Save round trips for three games, with progress in all three. Each round trip wipes only
  its game and requires the progress of every game to be unchanged afterwards.
  `multigame_test.py solve GAME` makes progress by typing the first level's reference
  into the UI.

All passed. After the client patch, these were run again on the published APK and passed:
`upgrade-full`, `world-map`, `all-games`, `fresh`, `robo`, `ui_test.py`, `solve` and the save
round trips. The others ran on the APK built before the patch, which differs only in the
client (its script bundle and `index.html`).

### Sources and licenses

This repository is under the MIT License (`LICENSE`).

The APK also contains GPLv3 parts:
- the lean4game client;
- GameServer, which every game compiles;
- STG4.

It links GMP (LGPLv3) statically into the engine. `LICENSES.md` covers:
- every part of the APK and its license;
- what the app changes in the GPLv3 parts: the client patch and `bridge.js`, and the
  stubbed proofs in the compiled modules;
- the right to modify and relink the engine with another GMP;
- installing a modified APK;
- that library proofs are not on the device, so the app cannot audit the libraries.

The client is lean4game at a pinned revision with `client/world-layout-dagre.patch`, built by
`client/build-client.sh`. Upstream lays out the world map with cytoscape-klay, which bundles
klayjs (EPL-1.0, not compatible with the client's GPL-3.0). The patch lays it out with
cytoscape-dagre and dagre (MIT), top-down, with node and rank spacing 20 like klay's
defaults. On the world graphs of all eleven games:
- the closest two worlds are 21 units apart, as with klay;
- no edge points upward;
- the maps are about as large: shorter, and some wider (Reintroduction 84 × 213 units,
  against klay's 42 × 287).

The patch changes the client's dependency, the layout call, its type declaration and the
lockfile: klayjs and cytoscape-klay out; cytoscape-dagre, dagre and graphlib in; lodash no
longer development-only. It has no other changes.

`BUILDING.md` describes how to rebuild the APK, also from the source archive alone, and how
to relink the engine with a modified GMP. For that, `engine/build-lean-android.sh` takes
`LEAN_SRC_HASH` for a Lean source tree without git.

Each release is published with two files made by `tools/make_source_archive.py`:
- `lean-offline-VERSION-source.tar.xz`, which contains:
  - this repository at the release commit;
  - the lean4game client;
  - the registry tarballs of the npm packages that can be bundled into the client, checked
    against `package-lock.json`. Left out are development dependencies, native binaries
    for a platform (build tools) and packages shipped inside another package;
  - Lean, libuv, OpenSSL, CaDiCaL and mimalloc at the built revisions;
  - GMP's release tarball, checked against its SHA-256;
  - every game at its pinned commit;
  - every Lake package of the games' manifests.

  `SOURCES.md` inside lists each part's origin, revision and license files.
- `lean-offline-VERSION-notices.txt`: `LICENSES.md`, then every distinct license text of
  these parts, and those of the Android libraries and the NDK's `libc++` (`--notice`).

For v0.4.0 the build inputs were checked against these sources:
- **Client:** `client/build-client.sh` on the archive's client source (no git) gives the
  APK's 72 client files byte for byte. They contain no klay code.
- **Lean:** `engine/patch-lean-sources.py` on Lean v4.36.0 gives exactly the two patched
  files of the engine build.
- **GMP:** the engine build's GMP source is the release tarball's, file for file.
- **Games and packages:** every game and Lake package was built at its pinned revision.
  The only change in a checkout is the date in `.i18n/*/Game.pot`, which `lake build`
  rewrites and the APK does not contain.

## Building with Nix

`nix build .` builds the unsigned APK on x86_64 and aarch64 Linux (`BUILDING.md`). The flake
pins nixpkgs (nixos-26.05). Every part is a derivation, and the existing scripts do the work:
- `engine`: `engine/build-lean-android.sh`, with the pinned sources put in place;
- `client`: lean4game with `client/*.patch`, its npm packages fetched by hash;
- `mathlibCache`, `game-REPO` (one per game) and `content` (their trees merged);
- `apk`: `scripts/apk-inputs.sh`, then Gradle offline, `scripts/check-apk.sh` and the JVM unit
  tests.

Signing is separate (`nix run .#sign`).

### Android tools on aarch64

Google ships the NDK's compiler toolchain and `aapt2` only for x86_64 Linux. On aarch64 the
flake runs these same programs under QEMU user-mode emulation (qemu-user 10.2.4), with an
x86_64 glibc from nixpkgs (`nix/x86-64.nix`).

The NDK's `bin/` holds a wrapper script per program on both hosts (`nix/ndk.nix`):
- clang starts itself (cc1, when it also links) and the linker as subprocesses, which an
  emulated program cannot exec. With `-no-canonical-prefixes` it takes its directory from
  `argv[0]`, the wrapper's, so these subprocesses go through the wrappers too.
- The NDK's store path differs between the hosts, and the NDK's CMake toolchain compiles with
  `-g`. The path would end up in debug information and so in the build ID, which stripping
  keeps. When compiling, the wrapper maps it to `/android-ndk` (`-ffile-prefix-map`).

`toolchain-test` (`nix flake check`) compiles C and C++, links, archives, strips, builds a CMake
project with the NDK's toolchain file and runs `aapt2` (also as a daemon). All its outputs are
identical on both hosts.

### Building offline

- **Lean's build without git.** Lean's CMake embeds the commit from `.git/HEAD`, which the
  derivation writes. It would download `leantar`; the host toolchain's is used
  (`-DLEANTAR`). It runs `/usr/bin/env bash`, which is rewritten in Lean's build templates.
  The engine script names the sysroot by a link in the build directory, because `lean`
  records the C compiler flags (for `leanc`) and the NDK's path would end up in the engine.
  GMP gets the NDK's `llvm-ar`/`llvm-ranlib`/`llvm-nm`, not the host's binutils.
- **Mathlib.** A fixed-output derivation of what `lake exe cache get` downloads: the build
  directories of Mathlib and the packages of its manifest. Its hash is the same on both hosts.
  It unpacks every file from the cache (`cache unpack!`), also those the cache tool needed
  itself, and leaves out the cache tool's own files, which name the toolchain's store path.
- **Games.** `lake build` offline. The Lake packages are fetched sources whose `.git/HEAD`
  names the manifest's revision, so Lake does not fetch them, plus writable copies of the
  Mathlib cache. The games build one after another (each `lake build` uses every core).
  `pack_game.py` takes the revision as an argument.
- **Gradle.** Gradle runs through nixpkgs' setup hook with the Maven artefacts recorded in
  `nix/gradle-deps.json`. They were recorded on both hosts, with the same result. `aapt2` comes
  from the Nix store (`android.aapt2FromMavenOverride`).

### Results

First with v0.4.0's inputs (before the fixes below):
- **Content:** byte-identical to v0.4.0's: 62,926 files, `games.json` and the closures. The
  v0.4.0 gates therefore hold for it.
- **Client:** identical to v0.4.0's 72 files.
- **Engine:** differs from v0.4.0's only in build paths. The installation check covers:
  AArch64, `linker64`, no store paths in the dynamic section, the githash, 16 KiB alignment.
- **Unsigned APK:** byte-identical on x86_64 and aarch64 (941,257,450 bytes, sha256
  `5d0038d2…`).
- **Against the published v0.4.0 APK:** the same 240 entries. The differences:
  - the engine's two libraries;
  - Gradle's version in `kotlin-tooling-metadata.json`;
  - the bundles whose files had other modes than 0644 (contents identical; the bundles' tar
    entries now always have 0644, which the app's untar ignores);
  - the bundle index and the bundles' `.src` stamps.

  The published APKs have WebView remote debugging on (the device tests drive the app
  through it), and so does the Nix build.
- **v0.4.1 (with the fixes below):** the unsigned APK is again byte-identical on both hosts
  (941,265,014 bytes, sha256 `8812145a…`).
- **Times on 16 cores:**

  | | Engine | Eleven games (in turn) | APK |
  |---|---|---|---|
  | x86_64 | 11 min | 35 min | 15 min |
  | aarch64 | 63 min (emulated toolchain) | 34 min | 12 min |

  The engine builds while the games do.

## Fixes from playing v0.4.0 (v0.4.1)

### Errors Lean did not report

In Robo (Babylon 5) `by_cases h : Even i` showed only "declaration uses `sorry`" (`i` is only
bound inside a sum). In NNG and Reintroduction, `rw [h]` with an unknown `h` did the same.
The official server with these games behaves the same.

Cause: these games declare their own versions of built-in tactics with exactly the built-in
syntax. Every such command then parses two ways, and Lean v4.36 loses the error of the failing
alternative: the tactic block stops there without a message. A 15-line example without any
game or Mathlib shows it (draft report for Lean).

Fix: `content/patches/REPO/tactic-priority.patch` adds `(priority := high)` to the game's 21
such declarations (`content/games.json` lists the patches; `build_game.py` and the Nix build
apply them):

| Game | Declarations |
|---|---|
| NNG | `rw`, `use`, `induction`, `cases`, `decide`, `left`, `right`, `rfl`, `have`, `let`, `suffices` |
| Reintroduction | `rw`, `use`, `induction`, `constructor` |
| Robo | `by_cases`, `induction`, `constructor`, `ring` |
| Number Theory | `have` |
| STG4 | `push_neg` |

Number Theory's `ring` already had it.

Upstream since:

- NNG4 has the same change (NNG4 #216, commit 777d1c2); the app pins that commit and no longer
  patches NNG4.
- STG4 replaced its `push_neg` macro with Mathlib's `push Not` (f169d44); the app pins a477a63
  and no longer patches STG4.
- Number Theory removed its own `have` (db68e7d), which refused `have h : T := proof` because
  lean4game did not show errors in its proof; the app pins 700156b and no longer patches Number
  Theory. Such an error is shown now, and `lost_errors.json` has a case for it.

`tools/prio_variants.py` compares each patched game with the unpatched one, each built and
checked in its own Lake workspace. It runs every case of the gates plus, for each reference
step using a patched tactic: the step alone, the step twice, and the step with an unknown
name. Every reference solution completes in both variants, and nothing is unexplained:

| Game | Cases | Same | Lost errors (now reported) | Explained differences |
|---|---|---|---|---|
| NNG | 1,381 | 1,204 | 134 | 43 |
| Number Theory | 993 | 769 | 0 | 224 |
| Reintroduction | 2,060 | 1,992 | 46 | 22 |
| Robo | 1,887 | 1,879 | 3 | 5 |
| STG4 | 624 | 624 | 0 | 0 |

- **Lost errors:** all are "Unknown identifier", for `zzz` or for a hypothesis used before it
  exists (`by_cases h : a ≤ b` alone, `rw [hk]` alone). Among them is Reintroduction
  NaturalNumbersWorld 10's upstream solution (above): its `pred_comp_succ` does not resolve.
- **Explained differences:** all are at commands that fail in both variants. The patched
  variant:
  - adds the error the unpatched one lost (e.g. ``Unknown identifier `zzz` `` besides
    "induction failed");
  - drops the duplicate of an inventory message. The game server's check walked both
    readings of an ambiguous command, so e.g. "You have not unlocked the tactic 'have' yet!"
    came twice; these are the 224 of Number Theory;
  - shows other goals after the failed command, which the typewriter does not show.

  `prio_variants.py` accepts only these.

A first run of this comparison was wrong: both variants ran the unpatched game, because Lean's
server sets itself up with the Lake configuration of the level file's workspace and ignores the
given `LEAN_PATH`. Each variant now runs in its own workspace. (The gates of `run_gates.py`
compare installed trees, which have no Lake configuration, and were not affected.)

`tools/lost_errors.json` holds the reported cases. `tools/check_errors.py` (part of
`run_gates.py`) and `multigame_test.py errors` (on the device) require their error, no
warning about `sorry`, and an incomplete level.

The app also explains a check that Lean stops without an error (`CheckResults.kt`). In such a
result goals remain after the last command but no command has an error; otherwise the hidden
"unsolved goals" error is always there. Which command Lean stopped at is not known: the
commands from that one on show the goals from before it, but so does a command that changes
nothing. So the last command, usually the one just entered, gets the error "Lean stopped
checking the proof at this command or an earlier one without giving a reason …" (in the
client's language). The client then treats it as failed and puts it back into the input. The
warning about `sorry` is dropped unless the player wrote `sorry` or `admit`. The app
also drops repeated diagnostics of a step (same severity, message and position). Robo's
`by_cases` elaborates the player's proposition three times, so its error came three times.
JVM unit tests cover the cases (`android/app/src/test`, run by the Nix build).

### The client

Patches in `client/`:
- `goal-tabs-input.patch`: while another goal than the first is shown, the input is disabled
  and inserting hypotheses is off, as in the official site's client (a command applies to the
  first goal). The selection is reset for every new proof, result, level and mask.
- `display-intermediate-goals.patch`: lean4game's own later commit d49ed9a3, "Intermediate
  goal solved! 🎉" after a command that solves a goal.
- `inventory-same-names.patch`: items of an inventory tab that share their display name are
  shown by their full names (Robo calls both `Set.subset_iff` and `Finset.subset_iff`
  "subset_iff").
- `intro-code-blocks.patch`: an introduction or conclusion is split into chat messages at blank
  lines, but not inside a fenced code block. A conclusion with a blank line in its code (Logic's
  "And" world) showed the parts of the code as separate messages of raw text.
- `step-scroll.patch`: tapping inside a proof step selects it, and selecting a step scrolled each
  panel to the step's start. In a long step that jumped away from what was tapped (e.g. a
  hypothesis tapped to copy it); now the panel that was tapped in stays, the other one follows.

The app (`bridge.js`): tapping monospaced text copies it to the clipboard, as selecting it by
hand is hard on a phone. That covers `code` in texts, a goal's expression, a line of
hypotheses and a command. Buttons, links, inputs and tabs keep their function. The text
flashes; Android 13 and later confirm the copy themselves, and the app shows "Copied" before
that.

The panels do not scroll sideways either (also `bridge.js`). The page, a panel's body, the
proof, the chat and the inventory scrolled sideways as soon as something in them was wider than
the screen, so a sideways drag pulled the proof off the screen and showed the background. Long
lines wrap, and hints and messages scroll sideways in their own boxes. In the device test, a
2000 px wide element in the proof and a sideways drag move it by 236 px without the rule and by
0 px with it.

Device tests:
- `goal-tabs`: Robo Babylon 5 with several goals (older steps, insertion, the Raw mask, another
  level), and NNG's intermediate goal message;
- `inventory-names`;
- `errors`;
- `lost-retry`: with the test hook `loseError` (test builds), the app removes Lean's error
  for `rw [zzz]` as Lean v4.36 loses one; the check reports that Lean stopped, and the command
  can be corrected in the game;
- `copy`;
- `sideways` (with a control run in which the panels may scroll sideways again).

## Loading levels, and Lean that is gone (v0.4.2)

### Lean that is gone

A check on an instance whose Lean process had ended answered 500 ("Lean server exited"). The
app stops an instance after ten idle minutes, e.g. while it is in the background (the client
sends keepalives only from a level page, and not while hidden), and Android may kill Lean. The
client starts a new instance only after a 404, which the next keepalive got: up to a minute
later. Meanwhile the level showed "The proof could not be checked: …/check: 500", and then it
loaded. Now:
- a check on such an instance answers 404, also when the process ends during the check (its
  output ends a moment before the app sees the process end: the check waits for that, at
  most 5 s, else it would answer "Lean server exited", found by the device test); the
  client starts a new instance and checks again. Its patch shows neither 404 nor 409, so the
  page shows that Lean is loading;
- a check that takes longer than the timeout (120 s) ends its instance: it answers 504, and
  no later check shares a document with Lean requests it may still make;
- a check whose Lean worker crashed or exited (LSP errors -32902, -32901) is checked once more
  on a fresh document, within the same timeout;
- after three unexpected ends of a game's Lean within ten minutes, the app does not start it
  again (503 with an explanation) until the player taps "Start Lean again". Otherwise a system
  that keeps killing Lean, e.g. for lack of memory, would have the client start it endlessly.
  Checks of the dead instance then answer 503 too: with 404 the client asked to start Lean,
  got 503 and checked again, about 40 times a second (found by the device test);
- a Lean process that cannot be started is an error shown with the check (500), for the same
  reason;
- the client shows the server's explanation of a failed request, with a button to check again
  or to start Lean again.

### Levels with the same imports share a document

lean4game checks each level in a document of its own, the level's source file. Going to
another level starts a new Lean worker, which loads all the imports again: for a game with
Mathlib, most of a check's time. Now the levels whose sources import the same modules share one
document (`LevelDocuments.kt`): going to another of them changes the document's text after the
imports, and Lean keeps the imports it has loaded. 234 of Robo's source files import only
`Game.Metadata`. On the build host (Robo, `lake serve`) a level switch took 0.3 s instead of
5–7 s, also between levels whose sources differ in the blank lines after the imports.
- The key is the list of imported modules. A header of other syntax (block comments, `prelude`,
  `module`, several imports on a line) keeps the level in a document of its own. Were Lean to
  load the imports again, the check would only take longer.
- The document's file is that of the game module with the smallest name among those with the
  same imports: a real file of the game, which these imports cannot reach (the game's build
  would have an import cycle). Its module name appears only in Lean's generated (hygienic)
  names, e.g. a hint's `varNames` entry for an inaccessible variable.
- Up to two documents stay open (the least recently used is closed), one when the device has
  less than 1 GB available or is low on memory. A second Robo worker takes about 240 MB of its
  own memory; its 1.6 GB of library files are shared. When Android reports low memory, the app
  closes documents opened ahead of time and, if needed, all but the current one.

### Loading ahead of time

`POST /api/lean/instances/:id/prepare {world, level}` (not in lean4game's server) opens the
document of a level ahead of time, so that Lean loads its imports while the player reads. The
client asks for a world's first level on its introduction (which starts Lean for the game) and
for the next level once a level's result is there. The request waits until no check runs or
waits, then holds the check slot for a moment: a check that comes meanwhile waits for it. It
opens a document only if none has the level's imports yet and memory allows a second worker,
never closes the current document, and its failures are only logged. With the same imports
there is nothing to load.

### While a level loads

The page shows the level's introduction (on a phone; on a wider screen the chat shows it) and
its statement as Lean code (`descrFormat` of the level data, e.g. `theorem
image_preimage_subset … := by`), above the progress. The input is disabled and says what Lean is
doing ("Loading the libraries of the game…").

### Code blocks closed by "```."

Robo's documentation of `funext` ends a code block with "```." and its translations do the
same in two more places (`ExistsUnique` in English and Russian, "```," in `rw` in English).
Markdown does not take such a line as a closing fence, so the rest of the text showed as code.
`markdown-fence.patch` closes the block there and drops the punctuation: only inside an open
block, at most three spaces of indentation, at least as many of the opening fence's characters,
nothing but sentence punctuation after them. `tools/fence_scan.mjs` runs the client's function
over every text of the 11 games in every language: it changes exactly these 5 texts.

### Results

**Gates.** `run_gates.py` now also runs every case of `diff_check.py` as the app checks: the
levels of a world in chunks of 8 consecutive levels, each chunk in one Lean server that keeps
up to two documents, forwards (`shared`) and backwards (`shared-back`). Every result must equal
that of the level's own document, except the main module in hygienic names. On the installed
libraries of all 11 games, 0 differences and 0 errors, and every reference solution completes:

| Game | Levels | Cases | Own document (s) | Shared (s) | Shared, backwards (s) |
|---|---|---|---|---|---|
| Robo | 157 | 1,969 | 4.06 | 0.32 | 0.27 |
| Reintroduction | 158 | 1,972 | 2.16 | 0.31 | 0.26 |
| NNG | 79 | 929 | 1.73 | 0.29 | 0.26 |
| STG4 | 51 | 654 | 2.27 | 0.32 | 0.29 |
| Number Theory | 64 | 806 | 4.02 | 0.51 | 0.35 |
| Logic | 88 | 992 | 4.61 | 0.24 | 0.20 |
| Knights and Knaves | 59 | 738 | 2.95 | 0.30 | 0.25 |
| Linear Algebra | 43 | 548 | 8.11 | 0.71 | 0.53 |
| Program Verification | 48 | 598 | 4.34 | 0.48 | 0.40 |
| Geometry | 36 | 449 | 2.71 | 0.30 | 0.27 |
| Vector Calculus | 96 | 1,241 | 3.95 | 0.39 | 0.35 |

The times are the mean of a check, ten at a time on the build host; a shared document's first
check includes loading the imports. In Linear Algebra's VectorSpaceWorld 1 (all 18 cases,
both directions), the hygienic names of the statement's instances (`inst✝`) also differed in
a number: their context is named after the Runner's `the_theorem`, whose own hygienic name
contains the main module, and Lean names a declaration's context by a hash of its name. Shared
and backwards agree exactly, and nothing else differs; `diff_check.py` now numbers the contexts
in the order they appear.

**Device tests** (`multigame_test.py`; test hooks of test builds slow a check, shorten the
timeout or keep one document):
- `lost-instance`: NNG Tutorial 2. Lean killed while a command waits: its result arrives
  without an error shown. The instance stopped as after ten idle minutes: the last command
  completes the level (2.0 s).
- `crash-loop`: Lean killed three times; the third time a slowed check runs and another waits.
  The waiting check answers 503, the page says why and offers "Start Lean again", nothing
  starts Lean by itself, and the client makes 10 requests in 75 s. The button starts Lean.
- `worker-crash`: a worker killed while the level loads: the app checks again on a fresh one,
  and the level loads without an error (4.2 s).
- `level-switch`: Robo Babylon 4, 5, 6 and Cantor 1, 2, back and forth, with at most two
  workers: a new command's result in 0.6–1.6 s. Once 4.1 s, for Cantor 1 after its document
  was closed to open Cantor 3 ahead of time.
- `prepare`: a world's introduction opens its first level (Babylon 1 then ready in 0.3 s); a
  result opens the next level, of other imports (Cantor 2 then ready in 0.3 s).
- `timeout`: a check longer than the timeout offers to check again, and the instance's Lean
  processes end; the next level loads on a new instance (3.6 s), the one after in 0.9 s.
- `single-doc`: with one document, one worker; nothing is opened ahead of time; levels with
  the same imports still take 0.6 s.
- `trim` (`am send-trim-memory`): RUNNING_LOW closes the document opened ahead of time;
  RUNNING_CRITICAL leaves one worker and keeps the current level's document (0.8 s); a check
  during the trim gets its result.
- `loading-view`: Robo Samarkand 1 opened as Lean starts: while it loads, the introduction and
  the statement are shown, the input is disabled and says what Lean is doing; then the goal
  replaces the statement.
- `fence`: Robo's `funext` in the inventory: the code block, no "```", the text after it not
  code.

All passed on the final APK, and so did the regressions: `lost-retry`, `errors`, `goal-tabs`,
`copy`, `inventory-names`, `sideways`, `fresh`, `ui_test.py`, `solve` (STG4), `all-games`,
`world-map` and `upgrade-full` from the published v0.4.1. The unsigned APK has 941,285,702
bytes, sha256 `614b8998…`.

## Offline Mathlib documentation, and opening where the player was (v0.4.3)

### The documentation the games link to

GameServer gives an inventory item from Mathlib, Lean, Batteries or their dependencies a link to
the online documentation: `…/mathlib4_docs/find/?pattern=NAME#doc`, or
`…/tactics.html#userName-TACTIC` for a tactic. The client shows it as "Mathlib
documentation". The app has no network access, so these links needed one in the browser.

The eleven games link to 315 declarations and 60 tactics; texts add three anchors of
`Init/Prelude.html` and the documentation's start page. All games use the same Mathlib,
Batteries and core, so one set of pages serves them. `docgen/build_docs.py`:
1. collects every link from every game's data and translations;
2. finds the modules of the declarations and of the tactics with Mathlib's environment
   (`docgen/modules.lean`; a tactic by its documentation name, the first keyword, as Lean's
   tactic documentation and doc-gen4 name it): 121 modules;
3. documents exactly these with doc-gen4 (the tag of the Lean version), one module at a time
   into its database (`single`, or `genCore` for Lean's own), then renders them (`fromDb`):
   the complete module pages, `tactics.html`, the search index and pages. The first module
   is documented alone, the others in parallel: doc-gen4 stores the schema's hashes in a new
   database outside a transaction, and two processes starting together can both try to (one
   build failed with "UNIQUE constraint failed: schema_meta.key");
4. loads nothing from the network. MathJax 3.2.2 comes from its npm package, with the parts its
   loader may load next to it (TeX extensions, CHTML fonts, the menu's accessibility parts).
   JuliaMono is lean4game's copy. The polyfill is dropped, and Lato falls back to the system's
   sans-serif font;
5. checks that every link of every game reaches its target offline (the search index has the
   declaration and its page the anchor, `tactics.html` the tactic, a page the anchor), and
   that no page refers to a script, style or font elsewhere.

doc-gen4 documents a module in an environment of that module alone. For a module of `Init`
that lacks the notation of later modules (the coercion arrow of `Init.Coe`), so it left out
what it could not print: `Fin`, for one. `docgen/doc-gen4-init.patch` loads all of `Init`
too, as when `Init` is documented at once, as the online documentation is. One linked
declaration remains outside: `Bool.noConfusion` (doc-gen4 leaves out the `noConfusion`
declarations, so the online documentation lacks it too). It is listed in `EXCLUDED` with the
reason; the check fails if it appears or another goes missing.

The result has 237 files, 48 MB (5 MB compressed): the 121 module pages, 8 MB of MathJax and
3 MB of JuliaMono. Its pages link to about 300 other pages, which are not included; 487 of
138,800 links. In Nix it is the package `docs` (doc-gen4 and its five Lake packages pinned in
`nix/sources.json`, built offline; Mathlib's prebuilt files), without Nix
`docgen/build-docs.sh`. Both give the same files.

The client has the same JuliaMono under a hashed name. `scripts/apk-inputs.sh` keeps one
copy, the documentation's: it checks that the two files are the same and that only the
client's stylesheet names the client's copy, points that stylesheet at
`/__app/JuliaMono-Regular.ttf` and drops the copy. `MainActivity` serves that path from
`docs/fonts/`, as `ConsoleActivity` does for the console.

The app (`DocsActivity`): a link into the online documentation opens a screen of its own, at
the same path under `https://appassets.androidplatform.net/mathlib4_docs/`, served from the
assets `docs/`. The level stays as it is behind it, with its Lean, and back returns to it. The
screen's WebView has no bridge to the app and no file access. It serves only plain paths
inside the documentation; every other request is blocked, and other links open in the browser.
A page that is not included, and doc-gen4's page for a name it does not have (`404.html`), get
the app's page in the app's language: "Not in the offline documentation", what was asked for,
and a link to it online.

### Opening where the player was

When Android ends the app (in the background, or after a force stop, an update or back on the
first page), it started on the list of games. Now it opens the client's last page
(`ResumePath.kt`): every change of the WebView's history saves the route if it is one of the
client's game routes (`/g/OWNER/REPO`, with a world, a level or `conclusion`), or `/`. Only
exactly these shapes are kept: segments of letters, digits, `_`, `-` and `.`, not `.` or `..`,
no escapes. At start a saved route is used if its game is in the catalog. If its world or
level no longer has a level file (an update changed the game), or the game is not installed,
the app opens the game's world map instead. The documentation's screen does not change it.

### A build on a new machine

The Gradle dependencies recorded for v0.4.1 (`nix/gradle-deps.json`) included three files that
Google changes over time: the Play SDK index (`dl.google.com/play-sdk/index/snapshot.gz`) and
the indexes of maven.google.com. The release build's lint (`lintVital`) downloads them to
check the versions of the SDK and libraries. A build host that had them in its Nix store built
as before, but a new one failed on their hashes. The release build no longer runs lint
(`checkReleaseBuilds = false`, which does not change the APK) and the three entries are gone.

### Results

- **Documentation:** 379 links in the 11 games (315 declarations, 60 tactics, 3 anchors of
  `Init/Prelude.html`, the start page) reach their target, `Bool.noConfusion` excepted; 121
  modules, 237 files, 47.9 MB. The Nix package takes 2¾ minutes on 16 cores; without Nix
  (`docgen/build-docs.sh`'s steps) the files are the same.
- **APK:** 946,430,220 bytes unsigned (5.1 MB more than v0.4.2), sha256 `425b87fc…`. Without
  lint in the release build it is byte-identical to the build with lint.
- **Both kinds of build host:** from an empty Nix store, an aarch64 host (16 cores, 1¼ hours)
  built the same unsigned APK, byte for byte, as the x86_64 host (the tree before the last
  change of `DocsActivity`, `bf4a197a…` on both).
- **JVM tests:** `ResumePathTest` (the routes kept, malformed ones, a level or game that is
  gone) and `DocsPathsTest` (which links open in the app, which requests get files).
- **Device tests** (`multigame_test.py`):
  - `docs`: Robo Vieta 5's inventory, `funext`: its "Mathlib documentation" opens the app's
    documentation at the tactic, in view. A theorem's link (`find`) lands at the theorem,
    also as a fragment-only find (`Fin`, which the patch brings back). MathJax 3.2.2 renders
    `Finset.Icc`'s docstring. The search page finds `Finset.sum_insert`; the start page
    opens. `Bool.noConfusion` and a page that is not included
    (`Mathlib/Order/Basic.html#le_refl`) get the app's page with the right online link.
    Nothing is requested from outside the app. Back returns to the level without a reload,
    with the same Lean, and a command gets its result.
  - `resume`: after a force stop the app opens on the level (which loads), on the world map,
    on the list of games. Killed in the background, it opens on the level, which loads and
    checks with a new Lean. Rotation keeps the page; with Lean killed while the app was in the
    background, the page stays and a command gets its result. A saved level an update removed
    opens the world map, a game no longer there or a malformed route the list of games.
  - The device found three faults on the way: doc-gen4 asks for
    `SITE_ROOT + "/declarations/…"` (a double slash, which a web server merges, so the app's
    documentation now does too); the long pages' first scroll to the target landed elsewhere
    once they reflowed (the screen scrolls to it again when the page is complete); and code
    showed the fallback font's empty boxes until JuliaMono had loaded (`font-display: block`).
  - On the final APK, `docs`, `resume` and every test of v0.4.2 passed: `level-switch`,
    `prepare`, `worker-crash`, `single-doc`, `loading-view`, `fence`, `timeout`,
    `lost-instance`, `crash-loop`, `trim`, `lost-retry`, `errors`, `goal-tabs`, `copy`,
    `inventory-names`, `sideways`, `fresh`, `ui_test.py`, `solve` (STG4), `all-games`,
    `world-map` and `upgrade-full` from the published v0.4.2.

## Lean console (M3): design

PLAN.md §8 asks for a stateful Lean session: what one command defines, the next can use,
with outputs, errors, undo, reset and cancellation; and a scratchpad for ordinary source.

### The engine as a console (measured)

`tools/console_probe.py` runs the app's engine (`liblean.so --server` with the environment of
`LeanServer.spawn`) and the installed libraries on the arm64 rig (Android 14, 8 cores, 32 GB),
the way a console would: one Lean document, each command appended to it, undo by removing the
last commands. With `--stock` it sends the same commands to stock Lean and Mathlib on the
build host.

- **Answers:** without imports, 22 answers (the sequence of PLAN.md §8, 15 more commands:
  errors, an unfinished proof, `sorry`, Unicode, `IO.println`, `#print axioms`, `omega`,
  `decide`, a recursive definition; and two after undo). 21 are stock Lean's messages. The
  other is `#print` of a library theorem, which shows `sorry` as the proof (the reduced
  libraries). With `import Mathlib`, 11 of 12 commands give the stock messages: `ring`,
  `positivity`, `norm_num`, `linarith`, `decide`, `#eval` over a `Finset`, `#check`, and
  `#print axioms`, which lists `propext`, `Classical.choice` and `Quot.sound` as stock Lean
  does. The twelfth is `exact?`, below.
- **Time:** every command is answered in about 0.2 s, on the device as on the build host,
  with or without Mathlib: Lean checks only the new command. Undo takes the same. The first
  answer of a session, by header (warm file cache; memory of the Lean worker):

  | Header | First answer | Memory (not file-backed) |
  |---|---|---|
  | none | 0.45 s | 333 MB (48 MB) |
  | `import Mathlib.Data.Real.Basic` | 1.7 s | 1.1 GB (135 MB) |
  | `import Mathlib.Tactic` | 3.2 s | 2.0 GB (254 MB) |
  | `import Mathlib` | 5.7 s | 3.7 GB (418 MB) |

  The file-backed part is the mapped library files, which Android can reclaim. With a cold
  file cache (the first `import Mathlib` after the rig started), it took 46 s and 48 s.
- **Libraries:** the games' libraries together have all 8,712 modules of Mathlib, so
  `import Mathlib` works once every library bundle is installed: 2.7 GB more unpacked than
  on first launch, 4.2 GB in all. A module that is not there gets Lean's error ("object file
  … does not exist").
- **Restart:** a new server, opening the saved source again (`import Mathlib` and three
  commands), answers after 6.0 s.
- **Cancellation:** a command that does not end can be removed by an edit like any other:
  the next command is answered in 0.25 s. But Lean does not interrupt a pure loop (`#eval
  spin 0` of a `partial def`): its thread keeps a core busy until the worker ends. An
  elaboration that reaches `maxRecDepth` ends by itself, and a removed `IO.sleep` uses no CPU.
- **`exact?` with `import Mathlib` ends the worker** ("INTERNAL PANIC: out of memory").
  Observed: the number of memory mappings of the process grows to at least 1,027,006 (the
  highest sample; the rig's limit is 1,048,576); at 338,735 mappings, 141,375 were blocks of
  bionic's allocator, Scudo (`[anon:scudo:secondary]`), each with a guard mapping, and the
  process had 8.7 GB that was not file-backed. Stock Lean, which uses mimalloc, peaks at
  55,777 mappings and 8.6 GB (file-backed included). The likely cause: running out of
  mappings, because the engine is built with `USE_MIMALLOC=OFF` (since M1; the reason is not
  recorded), so Lean's large objects come from Scudo, which maps each large block
  separately. With `import Mathlib.Tactic`, `exact?` works on the device (3.9 GB at most,
  2.1 GB not file-backed) and gives the stock answer. The engine built with mimalloc answers
  `exact?` with `import Mathlib` too (see "The engine with mimalloc").
- **Memory mappings:** Lean maps five files of every module, so `import Mathlib` alone has
  56,620 mappings. Linux's default limit (`vm.max_map_count`) is 65,530; the rig has
  1,048,576, and a phone has what its kernel sets. For the games, a document importing
  `GameServer` and the game's `Game.Metadata` has at most 28,463 (Number Theory Game; Robo,
  Linear Algebra Game and Vector Calculus measured too).

### Design

**Session.** A console session is a header (import lines) and the commands entered so far,
kept as one Lean document: the header, then the commands, separated by blank lines (and
markers, see "Lean console: implementation"). Lean runs a command only when the player asks
for it.
- Run: the command is appended and the session saved (before Lean checks it, so that nothing
  is lost), the document is sent (`didChange`), and Lean's answer is `waitForDiagnostics` for
  that version. Each version's diagnostics, all of them, are given to the header and to each
  command by their lines, and replace what these showed before: an import error shows at the
  header, and no earlier answer stays stale. They are Lean's text: the output of `#eval`,
  `#check` and `#print`, warnings, errors with their goals.
- Undo removes the last command, Reset all of them; a changed header starts the session over
  (Lean loads the new imports). When every command has its answer, this is an edit of the
  document. When a command that is removed has no answer yet, the console ends its Lean (the
  server and its worker), as Stop does: Lean may not interrupt a command, and an edit leaves
  it running (above).
- Every answer carries its document version; an answer for an older version is dropped.
- Stop (the Stop button, or no answer after a while) ends the console's Lean and starts a new
  one with the header only. The commands before the stopped one keep their saved answers and
  are checked again on Continue.
- After the app was killed, the saved session opens with its saved answers, and Lean loads
  the header only. Continue checks the saved commands again, all of them. Elaborating a
  command can run code (`#eval`, `run_cmd`, macros, elaborators), so the console never checks
  saved commands without the player asking (PLAN.md §8: no automatic replay of side effects).
  With `import Mathlib`, Continue takes about as long as loading the header (6 s for three
  commands, above). Until Continue, Run is disabled and Undo only edits the saved commands.
- Export: the session as a `.lean` file, through the document picker.

**Lean instance.** Lean's language server (in the end its file worker, see "Lean console:
implementation"), not the community `repl`: the app already runs and talks to `lean --server`, the scratchpad needs it anyway, and there is no second program
to cross-build for each Lean version. The console has its own `lean --server`, apart from
the games': using the console does not touch a level, its document or its inventory, and a
game's check does not wait for the console. It starts as in `LeanServer.spawn`, with
- `LEAN_PATH`: core and every installed library package except `GameServer` and `i18n` (one
  revision of each: all games use the same Mathlib and its dependencies);
- no options of a game, and a working directory without a lakefile.

The console asks `ContentStore` for the library bundles its header needs: none for Lean
only; for Mathlib, every library bundle (they are split by the games that use each file),
with the same progress display and storage check as a game. There is one console instance at
most; the app ends it when the console is not used for a while (as `trim` does for games),
and the saved session brings it back.

**Header.** Lean only (no imports; always installed; 0.45 s), or Mathlib, with
`import Mathlib.Tactic` by default (3.2 s, 2 GB), or any import lines. `import Mathlib` is
allowed, with a note that `exact?` and similar searches over all of Mathlib can need several
GB of memory (2.1 GB not file-backed on the device, with mimalloc). (Since v0.6.0 the app does
not have all of Mathlib, and the dialog no longer offers it: see "APK size".)

**Phone UI.** A new page of the app, not part of the lean4game client:
- the commands and their answers as a list, newest at the bottom, monospaced, tap to copy
  as in the games;
- an input box at the bottom: several lines, Lean's Unicode abbreviations (`\to` → `→`,
  vscode-lean4's table, Apache-2.0), Run, history (up and down);
- Undo, Stop, Reset, header and export in a menu, and Continue while saved commands wait
  to be checked;
- light or dark as the system is.

A list of commands is easier on a phone than a text editor: lean4web's own phone layout
replaces its Monaco editor with CodeMirror, which "has no Lean-integration".

**Scratchpad (second part of M3).** A multi-line `.lean` document with the goals at the cursor
(`$/lean/plainGoal`), messages, hovers and completion, on the same kind of Lean instance. The
editor (CodeMirror 6 with an LSP client, or lean4monaco) is chosen after the console, by
trying both on a phone.

**Engine (before the console).** Built with mimalloc, as stock Lean is: done, with every
gate, the device suite and the console probe again (see "The engine with mimalloc"). The
measurements above are of the engine before.

**Tests.**
- JVM: a session's document (each command's lines, diagnostics to the header and commands,
  undo, saving, opening a saved session without checking it).
- Device: through the UI, the sequence of PLAN.md §8, undo, an import error, Stop and Undo on
  a loop (no Lean process left running), killing the app and reopening the session (nothing
  runs before Continue), a header change, export, and a level and the console used at the
  same time, each keeping its own state.
- The console's answers to the tests' commands compared with stock Lean
  (`console_probe.py --stock`).

**Not in M3:** an OS terminal or stdin for programs, compiling native code, Lean projects
(M5), "try in console" links (M4), a game's own modules as a header (possible later, with the
game's `LEAN_PATH`).

## Lean console: implementation (v0.5.0)

The design above, with one change: the console runs Lean's file worker itself, not `lean
--server`.

**Lean.** `lean --worker file://…/Console.lean` (`LeanLauncher.start`, the environment of the
games' Lean). With `lean --server`, the server's watchdog starts a worker that crashed again at
the next change of the document, with the whole document, so the saved commands would run again
without the player asking. The worker alone reads `initialize`, which it does not answer, and
`didOpen`, and it ends when its input ends. A crash ends the process (the console sees its
output end). A header that Lean cannot parse or import is a "fatal error" of the document
(`$/lean/fileProgress` with kind 2; Lean's `isFatal`, set only for the header), and Lean
publishes the error before it answers `waitForDiagnostics`: the console shows the error at the
imports and ends Lean.

**Engine.** `ConsoleEngine`, one per app process, apart from the games' `LeanServer`:
- Every change happens under one lock and is saved (`files/console/session.json`, written to a
  temporary file and renamed) before the lock is released and before Lean sees it. A command
  that cannot be saved is not run (507, "could not save the session").
- Lean is talked to on one thread. Each request has a number: a reply to a request that was
  replaced (Stop, Undo, a new header) is dropped, as is a diagnostic of an older version.
- A check: the new version (`didChange`, the whole document), then `waitForDiagnostics` for
  it. Lean publishes a version's diagnostics, all of them, before it answers (its
  `waitForDiagnostics` waits for the reporter; without `incrementalDiagnosticSupport` every
  publication has all of them). `ConsoleSession.assign` gives each message to the header or
  to the command whose lines, with the lines after it, contain its start; a message past the
  end to the last command. Lean reports an unfinished command's parse error at the command's
  last token, so it stays with that command.
- Each command is read on its own. After a parse error, Lean skips everything up to the next text
  that parses as a command, and reports nothing while it skips (`Parser.parseCommand`). So
  `b : B` followed by `x : B` and `let z := y x`, each its own command, gave one error, and the
  others showed as checked. Between two commands the document therefore has, with blank lines
  around them, two commands `#print "«console»"`. A command that parses ends the skipping. Lean
  prints the first marker at its line only if the command before it ended there. The second
  marker is there for a command that starts with an unclosed `/-`: the comment breaks the
  command before it, which is then the second marker.
- A command after the first is *unconfirmed* when the first marker before it is not among the
  diagnostics. Then Lean may have read it as part of an earlier command (an unclosed comment,
  string or `«name»`, a `mutual` block over several commands), or found its way back to it. Lean
  4.36 does both: after `#eval "abc`, a later `#eval 4` answered `4` without the marker before
  it. So nothing more is claimed. The page shows its messages and a note instead of "Checked".
  Messages on the markers' lines are not shown: the markers, and what Lean says when a command
  runs into them. An unfinished command meets the markers' `#print`, so Lean's "unexpected token
  '#print'; expected …" becomes "unexpected end of input; expected …", Lean's words when the
  command is the last. That happens only when the command has no `#print` of its own from the
  message on. Export writes the commands without the markers.
- Lean ends on Stop, after 5 minutes without an answer, on a crash, a header change, low memory
  while the console is not shown (`onTrimMemory`), or after 10 minutes in the background.
  Every command is then unchecked: the next Lean loads the header only, and Continue checks the
  commands again. Loading a header has its own limit (5 minutes, the time to install libraries
  not counted); a header with an error, or that ends Lean, is not loaded again by itself.
- Stop during Run gives the command back: into the input if it is empty, and into the history.
- A command may not start with `import`, `prelude` or `module` (after comments): as the first
  command Lean would read it as part of the header. The page opens the imports dialog with
  import lines typed into the input, the rest of the input stays.

**Libraries.** `index.json` has a `console` part (`content/make_bundles.py`): the console's
`LEAN_PATH` (core, then every library package but GameServer and i18n, one revision of each)
and the bundles with these packages' files. A header with an import installs all of them
(`ContentStore.ensureBundles`, with the games' progress and storage check), so that Lean needs
nothing more.

**Page.** `console/`: plain JavaScript, bundled by esbuild with vscode-lean4's
@leanprover/unicode-input into `assets/console/console.js` (`console/build-console.sh`, with
the client's npm packages). `ConsoleActivity` shows it at
`https://appassets.androidplatform.net/__app/console/`, the client's origin, so that it has
the client's language (`i18nextLng`), and serves only `assets/console/` and JuliaMono. The
client's menu opens it (`client/console-link.patch`: `/console`, which `MainActivity` opens as
the activity). The page and the app talk through `LeanBridge`
(`WebViewCompat.addWebMessageListener`, for that origin only): the page sends requests (run,
continue, stop, start, undo, reset, header, draft), copy, export and close; the app sends the
state after every change. Every state has a number, larger than the one before, and the page
shows no state older than the one it shows (a reply and a state sent after a change can arrive
in either order). Run leaves the command in the input until the app has saved it; text typed
meanwhile stays, and is then saved as the draft, and a command that comes back meanwhile (Stop,
a crash, imports that cannot be loaded) stays too. The abbreviations' adapter for a textarea
is the app's own (the client's is GPL-3.0 and written for its editor); it tells the rewriter
every change, and does not replace an abbreviation while a keyboard composes a word.

**For learners.** A Lean newcomer from the games typed `b : B`, `x : B`, `y : B → C` and
`let z := y x` as commands, the way the games show hypotheses, and could not tell what the
console wants. So:
- *Edit* on the last command (`ConsoleEngine.edit`, one operation): the command is removed, as
  Undo does, and its text becomes the draft, saved before Lean sees the change (if the session
  cannot be saved, nothing changes); the page puts it into the input. Text typed while the
  page waits for the reply stays unless the player takes the command (it is in the history).
  With a proof that ends early, this is the games' step by step: Lean's "unsolved goals" shows
  the hypotheses and the goal, Edit, add a tactic, Run.
- *Examples*, in the log of a session without commands and in the menu: `#eval`, `#check`, a
  `def` and its use, a proof with tactics run as one block, the same proof ended early to show
  the goal, and hypotheses with `variable` and what `#check` builds from them. A tap puts an
  example into the input; it does not run it. The hypotheses come last: Lean adds a session's
  variables to the context of each later `example`, so the goals Lean shows would list them
  (with a `✝` where a proof reuses a name).
- *Hints* under a command whose first word Lean did not take as a command ("…; expected
  command" at it): for `x : B` (names, then `:`) `variable (x : B)`, which can be put into
  the input (Lean takes an unknown `B` as a new type or proposition), or the statement
  `example (x : B) : … := by …`; for a tactic, that it goes after `by`; for `let x := v`,
  `def x := v`; else the command words. And under a command that ends with `in`, which applies
  to the next command only (here: the markers).

**Tests.** JVM (`ConsoleSessionTest`, `ConsoleEngineTest` with a fake file worker on pipes):
the document and the messages' assignment, saving, Stop, Undo and Reset while Lean checks,
crashes, timeouts, fatal errors, installations that end after Stop, low memory, a session that
cannot be saved. On the device, `tools/console_test.py` (below).

### On the device

`tools/console_test.py` uses the console's page through DevTools as a player does (the
input, the buttons, the menu), on the arm64 rig, with the test APK:
- **Answers:** the 22 commands of `console_probe.py`'s `core`, typed into a fresh session, give
  the answers of stock Lean on the build host, but for the known `#print Nat.add_comm`; about
  0.3 s each, all from one Lean process. With `import Mathlib` (from the menu's Imports
  dialog: 590 MB of bundles, 2.7 GB unpacked, installed with the games' progress and loaded
  in 20 to 22 s in all), the 12 commands of `mathlib` give the stock answers, `exact?` too (12.4 s,
  with the engine of "The engine with mimalloc"). An import that does not exist shows
  Lean's error ("object file … of module Mathlib.NoSuchModule does not exist") below the
  import lines, and no Continue.
- **Stop, Undo, timeout:** a command that does not end is stopped, or undone, at once; no Lean
  process is left, and the commands before it wait for Continue. A command stopped before the
  page has Run's reply (the replies held back), or run with imports that cannot be loaded,
  comes back to the input.
- **No replay:** with the app killed, and with Lean killed, the session comes back with its
  answers and nothing runs before Continue (a command that writes a file shows it); a command
  handed back by Stop is still in the input.
- **Input:** abbreviations as typed, as tapped in the suggestions, during a keyboard's
  composition and unfinished at Run; history; Ctrl+Enter; import lines typed into the input;
  the draft after a restart; a slow reply to Run (the page's messages delayed by 1.5 s) and a
  reload of the page while a command runs.
- **Both:** a level and the console at the same time; the game's Lean processes are not
  touched by the console's.
- **Each command on its own** (`separate`): the newcomer's session (`b : B`, `h : ¬(B → C)`,
  `x : B`, `y : B → C`, `let z := y x`) gives each its own "expected command" error, and no
  "Checked"; an unfinished `theorem` says "unexpected end of input", before another command too.
  `/- a note` as the last command is a fatal error for Lean (as before the markers): the console
  ends Lean and hands the command back, as after a crash. After `#eval "abc`, `#eval 2` is
  unconfirmed (the string ends at a marker's quote); Edit takes both back; a saved session with
  the string, after Continue, too.
- **Edit** (`edit`), with the app's reply held back: text typed meanwhile stays, as the draft,
  when the player keeps it, and the note points to the history; else the command is in the
  input.
- **Learners** (`learner`): the examples in a new session and from the menu, each tapped and
  run, with the answer its text promises (the goal of the proof ended early); Edit continues
  that proof to the end; the hints (and none under an ordinary error); in Russian too.
- The menu entry, export through the document picker, the ten languages and dark mode.

## The engine with mimalloc (v0.4.4)

Lean's official toolchains allocate Lean's objects with mimalloc. The engine was built with
`USE_MIMALLOC=OFF` from M1 on, so its objects came from bionic's allocator, Scudo, which maps
every large block on its own; `exact?` with `import Mathlib` then ran out of memory mappings
(see "The engine as a console (measured)"). The engine is now built with mimalloc.

### Build

- `USE_MIMALLOC=ON` and `STAGE1_USE_MIMALLOC=ON`. Lean's CMake fetches mimalloc (v3.4.5 for
  Lean v4.36.0) while it configures; the build brings it instead, so that nothing is
  downloaded. `nix/sources.json` pins the tag that Lean's `CMakeLists.txt` names
  (`update-sources.py` reads it there), CMake gets the checkout as
  `FETCHCONTENT_SOURCE_DIR_MIMALLOC`, and Lean's runtime, which reads mimalloc from a fixed
  path in the build directory, through a link at that path. `build-lean-android.sh` clones
  the same tag.
- Lean's runtime compiles mimalloc into `libleanshared.so`, without replacing `malloc`: Lean's
  objects come from mimalloc, and libuv, OpenSSL, GMP and C++ still use bionic's `malloc`
  (so the engine still turns off heap pointer tagging at startup).
- The build fails unless stage1's `config.h` defines `LEAN_MIMALLOC` and `libleanshared.so`
  defines `mi_malloc` and `lean_alloc_small_object_core` (which only the runtime built with
  mimalloc has).
- `libleanshared.so` is 177.2 MB (181.0 MB before); the unsigned test APK is 2.1 MB smaller.
  mimalloc is MIT-licensed, and the source archive has it.

### The engine's gate on a device

`run_gates.py --device-lean tools/device_lean.py` tests the engine rather than the libraries.
`device_lean.py` is a `lean` that runs the app's `liblean.so` on an Android device over adb,
with the environment the app gives it. The build host installs the APK's bundles at the
app's own path (`/data/data/app.leanoffline/files/lib`), and every file installed there must
be on the device with the same SHA-256 (the app installs them as each game is opened). Then
for every game, Lean on the device and Lean on the build host check the same levels with
the same libraries, and `diff_check.py` requires the same results:
- every case of every level, as the app checks them (levels with the same imports in one
  document, in game order and backwards);
- the cases of the first level of every world, each with a server of its own;
- `check_errors.py`, on the device.

At most six servers run on the device at a time, and none may still run 30 s after a game.

### Results

The test APK with the new engine against the same APK with the old one (the same content;
only `libleanshared.so` differs), on the arm64 rig (Android 14, 8 cores, 32 GB):
- **Engine gate:** all 11 games passed: 879 levels, 10,896 checks as the app checks them,
  and 3,710 checks of 106 levels each with a server of its own; no difference from Lean on
  the build host, every reference completes, and the commands of `lost_errors.json` report
  their errors (3 hours). With the old engine, NNG4 and Number Theory passed the same way.
- **Time per check** on the device (mean; old engine in brackets):

  | | As the app checks | A server per case |
  |---|---|---|
  | NNG4 | 1.21 s (1.24 s) | 3.09 s (3.61 s) |
  | Number Theory | 1.30 s (1.37 s) | 4.91 s (5.84 s) |

  Loading is faster: in `level-switch`, Robo's Babylon 4 is ready 0.3 s after it is opened
  (1.3 s and 1.7 s in two earlier runs with the old engine), and going back to Cantor 1
  takes 2.8 s (3.8 s and 4.1 s).
- **Device tests:** every test of v0.4.3 passed (`device_test.py`, `ui_test.py`, the 28
  `multigame_test.py` tests, `solve` and the save round trip of NNG4, Robo and STG4,
  `upgrade-interrupted`, `upgrade-full` from v0.3.0 and v0.4.0, `upgrade_test.py` from
  v0.4.3, `all-games`). Two tests had assumed slower loading and were fixed: `worker-crash`
  killed the worker a second after it appeared, by when it could have loaded the level, so
  there was no check to repeat (it now kills it at once); `docs` measured the tactic's
  position before the long page's last reflow (it now waits for the target to be in view,
  which took up to 2.1 s).
- **Memory** (`tools/mem_probe.py`: one server as the app's, every level's reference solution
  twice, sampling every Lean process after each check and after a minute idle; the old
  engine in brackets). Lean's worker at most:

  | | Not file-backed | RSS | PSS | Mappings | Both rounds |
  |---|---|---|---|---|---|
  | Number Theory (128 checks) | 183 MB (285 MB) | 2.41 GB (2.51 GB) | 2.32 GB (2.43 GB) | 28,549 (28,591) | 535 s (660 s) |
  | NNG4 (158 checks) | 90 MB (132 MB) | 1.21 GB (1.26 GB) | 1.13 GB (1.18 GB) | 13,377 (13,401) | 413 s (475 s) |

  After a minute idle the workers keep 178 MB and 87 MB not file-backed (279 MB and 130 MB).
  The server's own memory not file-backed is 12 MB (26 MB). Only reserved address space
  grows: the server's virtual size is 17.4 GB (16.4 GB); the worker's stays about 25 GB. On
  16 KB pages, Number Theory's worker is alike (187 MB not file-backed, 28,488 mappings), and
  Lean ends a second after the session closes.
- **Console** (`console_probe.py`, all scenarios): `exact?` with `import Mathlib` now answers
  as stock Lean does (`exact Nat.lt_two_pow_self`, after 12 s), so all 12 Mathlib commands
  give stock Lean's messages; the 22 commands without imports give the same as before.
  Checked as a file (`lean FILE`), it peaks at 55,931 mappings (stock Lean 55,777), 5.6 GB
  RSS (stock 8.6 GB) and 2.1 GB not file-backed. With `import Mathlib.Tactic` it peaks at
  2.9 GB, 0.9 GB not file-backed (3.9 GB and 2.1 GB before). The first answer, by header
  (before → now):

  | Header | First answer | Memory (not file-backed) |
  |---|---|---|
  | none | 0.44 → 0.32 s | 48 → 33 MB |
  | `import Mathlib.Data.Real.Basic` | 1.7 → 1.3 s | 135 → 88 MB |
  | `import Mathlib.Tactic` | 3.1 → 2.5 s | 253 → 158 MB |
  | `import Mathlib` | 5.7 → 4.6 s | 418 → 266 MB |

  A restart with `import Mathlib` and three commands answers after 4.7 s (5.9 s). `import
  Mathlib` alone has 55,859 mappings (56,620).
- **16 KB pages:** Android 15 and later allow devices with 16 KB memory pages. In a chroot
  with the system of Android 17's 16 KB arm64 emulator image (its page-size-agnostic linker
  and libc), on an arm64 Linux kernel with 16 KB pages, the engine runs (page size 16,384),
  and the engine gate passed for NNG4 and Number Theory: 1,735 checks as the app checks them
  and 588 with a server per case, no difference, no Lean process left 30 s after each game
  (rerun with this version's APK; the first run had looked for Lean processes at once).
- **Android 10 (API 29, the app's minimum):** the redroid image of Android 10 does not start
  on the test rig, whose arm64 CPU cannot run its 32-bit zygote. In a chroot with the system of
  Android 10's arm64 emulator image (its linker and bionic, the runtime APEX), the engine gate
  passed for NNG4 and Number Theory: 1,735 checks as the app checks them and 588 with a server
  per case, no difference, no Lean process left. Android 10's linker warns about an unused
  entry (type 0x70000001) of `libc++_shared.so`; the library is the NDK's, as before.
- **Both kinds of build host:** the engine built on an aarch64 host is byte-identical to the
  x86_64 host's (the same NAR hash; 58 minutes on 16 cores, from an empty store).

## The order of the games (v0.4.4)

The app listed the games in the order of the official server's landing page (`featuredGames`
in its configuration), with Robo second. The server's maintainers set that order by hand; it
is roughly the order in which the games were published, and no reason for it is documented
([server.md](https://github.com/leanprover-community/lean4game/blob/main/doc/server/server.md),
[publish_game.md](https://github.com/leanprover-community/lean4game/blob/main/doc/game/publish_game.md)).
A player who took the list as a path met Robo second, harder than the Set Theory Game after
it. lean4game's `Prerequisites` field was meant to name other games but "has never been used
in practise" ([lean4game#623](https://github.com/leanprover-community/lean4game/pull/623)).
The community's only advice is to start with the Natural Number Game
([learn page](https://leanprover-community.github.io/learn.html)).

Every game starts from zero: players can arrive at any game from the landing page, so its
first level introduces one tactic and nothing else is unlocked. No order keeps games from
teaching `rfl`, `exact` and `intro` again; an order can raise the mathematics and the amount
of Lean gradually.

### What the games expect, and how they relate

- **Natural Number Game** (Kevin Buzzard; Lean 4 version with Jon Eugster, 2023): "a good
  first introduction to Lean". The Lean 4 version dropped the Lean 3 version's logic worlds,
  leaving "plenty of room for a logic game"
  ([Zulip](https://leanprover-community.github.io/archive/stream/187764-Lean-for-teaching/topic/Natural.20numbers.20game.20Lean4.html)).
- **A Lean Intro to Logic** (Mark Fischer, November 2023), started the day after that thread
  proposed a separate logic game: the logic tactics every later game uses.
- **Set Theory Game** (Daniel Velleman, author of *How To Prove It*, November 2023): "based on
  the Natural Numbers Game", subtitled "An introduction to mathematical proof".
- **Knights and Knaves** (Jad Abou Hawili, 2024): logic puzzles that need "no pre-requisite
  knowledge"; its last world uses sets.
- **Number Theory Game** (Konstantin Belyanin, 2026): in the Natural Number Game's style, from
  divisibility to the Chinese Remainder Theorem, on the integers.
- **Hilbert Geometry** (Marc Masdeu, for a 2024 summer school): axiomatic geometry, "No Lean
  experience needed".
- **Reintroduction to Proofs** (Emily Riehl, for a first-year seminar, 2025): proofs in
  dependent type theory; the longest game, 158 levels.
- **Robo** ("Scribble" in English; the ADAM project, HHU Düsseldorf): topics of the first
  year of a bachelor's degree in mathematics, in the order in which they are taught. Upstream
  main now fills its Prerequisites: "Linear Algebra, Analysis, Set Theory, Logic" (after the
  app's pin).
- **Linear Algebra Game** (Duke University): Axler's *Linear Algebra Done Right*; loads all of
  Mathlib.
- **Introduction to Program Verification** (2026): automata, invariants, sorting; "Some basic
  Lean tactic experience helps".
- **Vector Calculus in Lean** (Andrew Pringle, 2026): requires "Completion of the Natural
  Number Game and single-variable calculus".

From the games' data (`.lake/gamedata` and the reference solutions the engine gate uses):

| Game | Levels | Tactics introduced | Steps of a reference solution (median / 90%) | Level text (median characters) | Mathlib modules loaded |
|---|---|---|---|---|---|
| Natural Number Game | 79 | 21 | 3 / 8 | 245 | 58 |
| A Lean Intro to Logic | 88 | 14 | 2 / 6 | 292 | 2,884 |
| Set Theory Game | 51 | 17 | 6 / 26 | 363 | 329 |
| Knights and Knaves | 59 | 23 | 6 / 19 | 252 | 633 |
| Number Theory Game | 64 | 9 | 4 / 8 | 469 | 2,884 |
| Hilbert Geometry | 36 | 14 | 3 / 10 | 717 | 2,884 |
| Reintroduction to Proofs | 158 | 18 | 4 / 12 | 530 | 44 |
| Robo | 157 | 36 | 3 / 6 | 65 | 1,749 |
| Linear Algebra Game | 43 | 38 (and 109 theorems) | 4 / 13 | 1,056 | 8,713 |
| Program Verification | 48 | 31 | 3 / 6 | 847 | 2,890 |
| Vector Calculus | 96 | 15 | 3 / 5 | 600 | 2,565 |

Solution length compares games poorly: Robo's and Vector Calculus's solutions are short
because their tactics are strong and the mathematics is in the statements. Robo introduces
the most tactics after Linear Algebra and explains the least in its level texts (its
explanations are in the inventory); its first level is `tauto` on
`¬((¬B ∨ ¬C) ∨ (A → B)) → (¬A ∨ B) ∧ ¬(B ∧ C)`.

### Three groups

The list of games now has three groups, easiest first, each under a heading. The order
within a group is a judgment.

- **Start here**, "No Lean experience and no university mathematics needed": Natural Number
  Game, A Lean Intro to Logic, Set Theory Game, Knights and Knaves.
- **Proofs and foundations of mathematics**, "Still no Lean experience needed; more
  mathematical content or more abstract topics": Number Theory Game, Hilbert Geometry,
  Reintroduction to Proofs.
- **University courses**, "Topics from university courses in mathematics or computer
  science": Robo, Linear Algebra Game, Introduction to Program Verification, Vector Calculus
  in Lean.

How it is done:
- `content/games.json` has a `catalog`: the groups in order, each with its games. The games
  still build in the order of `games`, each after the one before (`nix/default.nix`), so a
  new order does not rebuild them.
- `make_bundles.py` lists the games in `index.json` in the catalog's order, each with its
  `group`; every game of `games.json` must be in exactly one group. The bundles and the
  content version do not change, so an update installs nothing for it.
- `/api/games` passes each game's group to the client, and `tile-groups.patch` puts the
  group's heading (a title and what the games expect) across the grid before its first game
  (since v0.6.0 a panel per group, see below).
  The headings are in all ten languages of the client; the translations name the field
  ("Grundlagen der Mathematik", "основания математики", "数学的逻辑基础", ...) so that
  "foundations" does not read as "basics". Not every translation has been checked by a native
  speaker.
- Saves are kept by game, not by position, so progress is unaffected.

Results on the arm64 rig:
- The APK differs from the one before only in the client (its script bundle, style sheet and
  `index.html`), `index.json` and `classes.dex`; the content version and the bundles are the
  same.
- `multigame_test.py catalog` (new): `/api/games` lists the games in the catalog's order with
  their groups; in English and German, each group's heading comes before its first game, with
  its title and description, on a row of its own. On v0.4.3 the test fails, as it should.
- `fresh`, `world-map`, `all-games`, `ui_test.py` and `upgrade-full` from v0.4.3 (with
  progress) passed, on a build whose headings had earlier texts (the only difference).
- The headings were looked at in all ten languages on the device; titles of up to 47
  characters take two lines on a phone 360 dp wide.

### Groups as panels (v0.6.0)

On a phone a game's tile is about a screen tall, so a heading between two tiles reads as one
more caption, and while the games scroll by nothing says which group they are in. The user
tried 0.5.0: "Groups are still not separated visually."

What changed (`tile-groups.patch`):
- Each group is a panel with rounded corners in a colour of its own (light emerald, amber
  and violet; darker shades in the dark theme), with the group's games on it. The tiles have
  the page's background, so they stand out from the panel.
- The title has a round badge with the group's number (1, 2, 3, in the group's colour) and
  stays at the top of the page's scrolling area while the group's games scroll by. It has
  the panel's colour, so the tiles pass under it. The panel clips its content without making
  a scroll container (`overflow-clip`), so the title sticks to the page's scrolling area.
- The description follows the title and scrolls away with the games.
- Games without a group, if a build has any, are shown as before.

Results on the arm64 rig:
- `multigame_test.py catalog` (extended), in English and German: the groups in order with
  their games, each panel opaque and of another colour than the one before, its title bar of
  the panel's colour, the number, title and description; scrolled to the middle of a group,
  its title is at the top of the scrolling area (within 2 px).
- `app_texts_test.py` passed on this build too. `upgrade-full` from 0.5.0 and the console's
  tests passed on a build without this change; the two APKs differ only in the client's
  script, style sheet and `index.html`.
- In the dark theme (screenshots of each group, at its start and scrolled to its middle):
  the panels are of three dark colours, the tiles stand out from them, and the title bar
  hides the tiles that pass under it. (Since the settings page is gone, the app shows only the
  light theme; see below.)

### No settings page; covers and short texts whole (v0.6.0)

The user tried a test build: the settings page offered nothing of use in the app. The language
is chosen in the app bar; only the mobile layout works on a phone; the flags were empty boxes
(react-country-flag loads their images from the web); locked inventory items are best shown;
the dark theme does not look good; and "save my settings" had nothing to save, as the language
(i18next's `i18nextLng`) and the progress (the games' own) are kept anyway. And the Vector
Calculus cover was cut at both sides.

`zz-mobile-only.patch`: the preferences are fixed (mobile layout, light theme, locked items
shown, languages by their codes) and no longer stored; the settings page and its menu entry
are gone, and its old address (e.g. as the last page) opens the games; react-country-flag is
removed from the client's packages, and the flags from its languages. A game's cover is shown
whole in its own proportions: the covers are made for the website's tile, 500 px wide (Vector
Calculus's and Logic's are 500x200, the others 1.3 to 2.5 times as wide as tall), and the box
of fixed height (200 px) with `object-cover` cut the sides off on a phone, more so since the
group panels made the tiles narrower.

In the second test build the user found the end of a game's short description over its cover
(the Russian one of the Program Verification Game, three lines long): the box clamped it to two
lines (`line-clamp-2`, height `2lh`) with padding below, and the clipped third line showed in
the padding. The box now has a minimum height of two lines and grows with the text. And the user
asked for only the chart of the Vector Calculus cover, as large as the tile allows: the cover's
left part repeats the game's title, which the tile shows above it. games.json's `cover_crop` of
the game, the viewBox `297 2 196 196` (the chart's grid is 180x164 at 305,18), makes
finalize_content.py replace the SVG's viewBox, width and height (nothing else of the image), so
the tile shows the chart square, as wide as the tile. The cover is the author's own artwork
under the game's MIT license.

Dropping the desktop layout's code and the dark styles was not done: the whole client is 7 MB
(its script 1.9 MB) in an APK of about 950 MB, so it would save tens of KB for a large change to
the upstream code.

## Credits, texts about the website, and our translations (v0.6.0)

The user asked for three things: no texts that make sense only on the website (its server, the
university's hosting, saving in the browser); every author of every part credited with a link
to the original, the games' on each game's page; and the missing translations of the games
done by us (Claude and Codex translating and reviewing, the user supervising), natural in
style, cross-checked with the closest languages, to be offered upstream later.

### Credits

- About page (client `zz-app-texts.patch`, `/api/credits`): the app itself first, then each
  part with its version, authors, link and license, by group, then every game. The data is
  `credits.json`, made in the build by `credits/make_credits.py` from
  `credits/components.json`, the pinned sources and the client's npm packages, with the
  notices (`notices.txt`: LICENSES.md and every license text), which the About page opens.
  Each part of the notices belongs to an entry, and each entry has a license text unless it
  says why not. The games are named as their tiles name them, through each game's translation
  (Robo's title is a key of its translations: "Scribble" in English, «Знайка» in Russian).
  A game's languages with the same translators share a line, so all the languages of our
  translation of a game take one line.
- Each game's page: its authors, original repository, license and translators
  (`content/games.json` `credits`), and for our translations "machine translation by Claude
  and Codex, reviewed by Boris Nagaev", or, where we filled the gaps of the game's own
  translation, "missing texts: ..." after its translators.
- `/impressum` (the server's legal page) opens About.

### Texts about the website

The privacy text speaks of the app's own storage. The games' "Progress saving" sections of
Game Info (NNG4, Logic, Linear Algebra, Hilbert Geometry) are removed in every language by
`content/i18n/OWNER/REPO/app-overrides.json` (exact passages, each occurring once; every
language with a translation of the entry must be listed, so that none keeps the website's
text). The app's own section about saving follows the game's info.

### Our translations

`content/i18n/OWNER/REPO/LANG/Game.po` (see its README): whole catalogs as upstream's would
be, for the pinned commits; `content/finalize_content.py` applies them and the overrides to the
packed games and adds LANG to the languages a game offers. The work, per game and language:
`tools/i18n_tool.py worklist` (numbered entries, code as placeholders `§n`, references in the
closest languages and the game's own translation if any), a translator (Claude) writing the
texts, `build` and `check` (placeholders and code, links, tags, headings, paragraphs,
backslashes), then Codex reviewing every entry; its fixes are applied before a catalog enters
the app.

- Russian: every game now offers it. Robo has its own; six are new, and four had gaps (NNG4
  14 entries, Set Theory 24, Number Theory 1, Reintroduction to Proofs 6).
- Ukrainian, Spanish, French, Italian, Brazilian Portuguese and German: every game now offers
  them. New where the game had none (Robo and the Set Theory Game have their own Spanish,
  Robo and NNG4 their own German); the Natural Number Game's gaps filled: fr 67, it 66, uk 67,
  de 14, pt-BR 11 entries.
- Chinese: the games' own for NNG4 (its gaps filled, 68 entries), Robo and the Program
  Verification Game; ours for the other eight. So every game now offers it.
- Korean: NNG4's own, its gaps filled (57 entries); ours for the other ten, Robo's from the
  German. Every game now offers it. Our Korean uses the client's names for levels, worlds and
  tactics (단계, 세계, 전략), where NNG4's own says 레벨, 월드 and 택틱.
- Robo's original is German: its template's texts are rough English or keys, so ours are
  translated from the German, checked against its English.

What we found on the way:
- NNG4's fr, it, uk, zh and ko catalogs are in the old format (code in the text, no `§n`).
  The client still finds them (it falls back to the raw text as the key), but every entry with
  code fails a check that expects placeholders. Converted mechanically where the code is
  exactly the English's (208 to 235 entries per language); the rest had code errors (fr 7,
  it 14, uk 11, zh 34, ko 13 entries: wrong or stale code, keywords translated inside code,
  Cyrillic letters in code), fixed by the translators.
- lean-i18n doubles the backslashes outside code in the template, and the client doubles a
  text's backslashes to look it up, but shows a translation as it is: a backslash copied from
  the template shows (before quotes, or instead of a hard line break, as in the last lines of
  the Logic introduction in our Russian). The check now compares the backslashes with the
  game's text; fixed in 71 entries of our Russian and 9 of NNG4's own pt-BR and ko.
- Buttons the client no longer has: NNG4's English says "Show more help!" (now "Next hint"),
  and old translations "Leave world" where the English says "Home". The translations use the
  client's words.
- Errors in the games' English, our deliberate differences from it, and typos are listed per
  game for the pull requests upstream.

## APK size (v0.6.0)

The user asked what takes the APK's space and how to cut it, and decided that a large saving
matters more than the console's being able to import all of Mathlib. test10 was 951 MB:
Mathlib 572 MB (310 MB of it used by Linear Algebra alone), Lean's core 187 MB, the games'
own bundles 84 MB, `libleanshared.so` 52 MB, the rest 56 MB. Of the 3.75 GB of unpacked
libraries, Mathlib's public `.olean` parts are 1.83 GB (about 420 MB in the APK).

### Linear Algebra imports what it uses

Its `Game/Data.lean` imported all of Mathlib (`import Mathlib -- TODO: minimise import`), and
every level from Vector Space World on imports it. `content/patches/LinearAlgebraGame/
narrow-imports.patch` replaces that line with `import Mathlib.Tactic` (the tactics, as
before) and the 116 Mathlib modules that define a constant the game uses: one in the type or
value of a declaration of the game's own modules, or named in its sources (inventory and
documentation entries). The list comes from loading the built game and collecting these
constants' modules (`lake shake` works only for `module` files, and Mathlib's `#min_imports`
suggests imports only where every module needed is one; the game's are not).
Linear Algebra's Mathlib goes from 8,713 modules to 3,336, so the bundles that only it used
shrink from 1,335 MB unpacked (310 MB in the APK) to about 15 MB.

`tools/diff_check.py` compared the Lake build of the game before and after the patch: all 43
levels, 1,098 checks (reference solutions, with hovers, halves, wrong proofs, `simp`,
`decide`, `omega`, `rfl`, `trivial`, the inventory probes) give the same results, also as the
app checks (shared documents). A player's proof that uses a Mathlib theorem the game does not
use, through `simp`, `exact?` or by name, may now fail where it worked before; the levels'
inventories name only theorems the game uses.

### The console without all of Mathlib

The console's libraries were all of Mathlib only because Linear Algebra needed it. Now they
are the parts of Mathlib that the games use: all of `Mathlib.Tactic` and what the games
import besides. The imports dialog no longer offers "All of Mathlib: import Mathlib" and
says so under the `Mathlib.Tactic` choice; `import Mathlib` typed as other imports gets
Lean's error ("object file … does not exist") below the import lines, like any module that
is not there.

### Filtered `.olean` files

An `.olean` part is a compacted region mapped at the base address in its header; objects
refer to each other by absolute address, mostly to objects written shortly before.
`content/olean_filter.py` replaces each 8-byte-aligned word that is an address inside the
file by its distance back from the word's own offset (a map of the file's address range onto
itself that is its own inverse, so no flags are needed). zstd then compresses the `.olean`
parts about 9% smaller (Mathlib's `Order`, `Algebra/Group` and `CategoryTheory/Limits`:
−9.5%, −9.1%, −9.4%). `make_bundles.py` filters every `.olean`, `.olean.server` and
`.olean.private` file and marks each bundle `"filter": "olean-ptr"`; `ContentStore` undoes
it as it extracts (`OleanFilter`, with a test against the Python filter's output), and so
does `tools/install_emulate.py`. A bundle with a filter the app does not know is not
installed.

### Smaller things

- JuliaMono was in the APK twice (see "Offline Mathlib documentation"): 1.4 MB.

### Not done

- The four games that import `Mathlib.Tactic` whole (Logic, Number Theory, Geometry, Program
  Verification), with Linear Algebra: Mathlib that only they use is at most 68 MB of the
  APK. Narrowing them means choosing the tactics each keeps, and the console would lose
  `import Mathlib.Tactic`. Done in the second round, below.
- Stripping the IR bodies of core functions that have native code (at most about 50 MB; the
  interpreter reads an IR declaration before it looks for native code, and the compiler
  inlines from IR).
- Building `libleanshared` for size (`-Os`, LTO, identical code folding; 52 MB now).
- xz instead of zstd (see the results below). Done in the second round, below.

### Results

- APK: 950.6 → 613.8 MB (−336.8 MB, −35%; the JuliaMono change alone: 949.1 MB). Bundles
  886 → 551 MB: Mathlib 572 → 254 MB, core 187 → 179 MB, the games' own 84 → 76 MB, the other
  packages 42 → 41 MB.
- Unpacked libraries with every game opened: 4.2 → 2.9 GB. What opening Linear Algebra first
  installs: 593 MB → 2664 MB before, 270 MB → 1325 MB now. The console's libraries beyond the
  first launch: 2.7 → 1.3 GB.
- First launch on the test device (16 bundles, 1.48 GB unpacked, from cleared data): 8 s
  before, 9 s now (twice); peak Java heap 28–32 MB. The largest `.olean` part is 3.7 MB
  (`Mathlib/Tactic/Widget/StringDiagram.olean`). The first version of `OleanFilter`, with a
  `ByteBuffer` call and a `floorMod` per word, took 13–14 s; it now reads the words into a
  `LongArray`, and since `pos - o` lies in (−size, size) a conditional add replaces the
  division.
- Every file installed from the bundles is the file of the content tree, byte for byte: all
  36,264 (19,976 `.olean` parts) with `install_emulate.py`, and the same SHA-256s on the
  device after `multigame_test.py all-games` installed every bundle.
- Compression of real bundles, for comparison (tar of the bundle; decoding single-threaded on
  the build machine): the Mathlib bundle of 7 games, zstd -19 84.6 MB (1.6 s), with the
  filter 80.6 MB, zstd -22 with the filter 79.8 MB, xz -9e 72.6 MB (5.6 s), xz -9e with the
  filter 71.1 MB; core 188.5 MB (1.9 s), with the filter 179.8 MB, xz -9e 160.1 MB (12.4 s),
  xz -9e with the filter 155.9 MB. xz would save about 60 MB more, unpacking 3.5 to 6.5 times
  slower and with a decoder of its own in the app.

## APK size, second round (v0.6.0)

The user chose the two largest remaining savings: xz instead of zstd, and no `Mathlib.Tactic`
in the five games that imported it whole.

### Five games import what they use

Logic, Number Theory, Geometry, Program Verification and (since the first round) Linear
Algebra imported `Mathlib.Tactic`. A player can use only the tactics of a game's inventory:
GameServer's `findForbiddenTactics` reports any other as "not available in this game" (an
error at the default difficulty), and likewise theorems outside the inventory. These games'
inventories are small: 9 tactics (Number Theory), 14 (Logic), 13 (Geometry), 31 (Program
Verification), 38 (Linear Algebra).

`tools/narrow_imports/narrow_game.sh` writes each game's `narrow-imports.patch` from its Lake
build: a new module `Game/MathlibImports.lean` replaces every `import Mathlib.Tactic` (and
Linear Algebra's `import Mathlib`; its first-round patch is replaced). It imports
- the modules that define a constant the game uses or names (`used_modules.lean`, as in the
  first round);
- the modules behind the inventory's tactics (`tactic_modules.lean`): for each tactic syntax
  whose first token is a tactic of `.lake/gamedata/inventory.json`, the module of the syntax
  and of its elaborators and macros (Lean's `firstTacticTokens`, the tables of
  `tacticElabAttribute` and `macroAttribute`);
- for such a module `Mathlib.Tactic.X.Y…` the module `Mathlib.Tactic.X` when there is one, so
  that tactics with extensions in other files (`norm_num`, `positivity`, `ring`) keep them.

An inventory entry with no tactic syntax must name a constant (Linear Algebra lists `Not` and
`ite`), and every constant must have a module; otherwise `narrow_set.py` stops.

The games' Mathlib goes from 4,900 or more modules each to 936 (Number Theory), 628 (Logic),
1,058 (Geometry), 1,483 (Program Verification) and 2,631 (Linear Algebra, from 3,336). The
union of all games' libraries loses 3,480 files, 303 MB unpacked of 1,235 MB of Mathlib: what
`Mathlib.Tactic` brought in that no game needs (the other games, Vector Calculus above all,
still need most of the tactics). `diff_check.py` compared each game's Lake build before and
after its patch (the reference solutions with hovers and halves, wrong proofs, single
tactics, the inventory probes, also as the app checks them). The cost: in the relaxed
difficulty, where the game allows other tactics and theorems, those outside the narrowed
imports do not exist; and automation (`simp`, `exact?`, `norm_num`) sees fewer lemmas, which
the reference solutions do not need.

### The console's common parts of Mathlib

With no game importing it, the app has no `Mathlib.Tactic`. The imports dialog's Mathlib
choice is now "common parts of Mathlib", eleven imports that the games keep: the
`Mathlib.Tactic` modules `Common`, `Linarith`, `NormNum`, `Positivity`, `Ring`, `FieldSimp`,
`IntervalCases` and `GCongr`, and `Mathlib.Data.Real.Basic`, `Mathlib.Data.Nat.Factorial.Basic`
and `Mathlib.Algebra.BigOperators.Group.Finset.Basic`. 135 of the 168 modules
`Mathlib.Tactic.X` stay in the app (lost are, e.g., `ModCases`, `Primality`, `ReduceModChar`,
`Explode`, `ITauto`, `CancelDenoms`); other imports may name any of them. `import Mathlib`
and `import Mathlib.Tactic` get Lean's error, as any module that is not there.

### xz bundles in parts

`make_bundles.py` compresses with xz (Python's `lzma`): LZMA2 preset 9e with `lc=0, lp=3,
pb=3` (literal and match positions by 8-byte word: Lean's files are mostly words) and a
dictionary of at most 32 MiB. On two real bundles, against zstd -19 with the filter: core
179.1 → 151.5 MB, the Mathlib bundle of 7 games 80.5 → 69.2 MB; plain `xz -9e` gives 155.2
and 71.0 MB, `lp=3, pb=3` about 2% more. A 32 MiB dictionary costs 0.6% against 64 MiB.

xz decodes slowly: XZ for Java (`org.tukaani:xz`, 0BSD, in place of zstd-jni) on the test
device's ART decodes the 984 MB core bundle in 26 s and a 378 MB Mathlib bundle in 11.4 s on
one core. So a bundle of more than 128 MiB is split into parts at module boundaries, each a
bundle of its own (`NAME.pN.tar.xz`; 0.2% larger), and `ContentStore` extracts several
bundles at a time: one per processor, at most as many as half the heap allows at 64 MiB each
(an xz decoder holds its dictionary; five at a time peaked at about 300 MB of heap).
Promotion (journal, moving the files, record) stays one bundle at a time in the order of the
list, so recovery is as before. When an extraction or a promotion fails, the install stops
the other extractions, waits for them and runs the recovery again (as a new process would):
the other bundles' staged files and a half-promoted bundle are removed before Retry checks
the free space (`multigame_test.py fail-retry`, with a test hook that fails one bundle). The index marks each bundle `"compression": "xz"`; the app installs no
bundle without it. `make_bundles.py` compresses the parts in parallel (`--jobs`, at most 16:
each worker holds a part and an encoder of about 0.4 GB).

### Results (second round)

- APK: 613.8 → 487.0 MB (−126.8 MB, −21%; from test10's 950.6 MB, −49%). Bundles 551 → 424 MB
  (57 → 76 bundles): Mathlib 254 → 167 MB (unpacked 1,235 → 931 MB), core 179 → 153 MB, the
  games' own 76 → 70 MB, the other packages 41 → 34 MB. zstd-jni's library (0.6 MB) is gone.
- What a game's first opening installs: Logic and Number Theory 239 MB → 1,183 MB before,
  57 → 368 and 73 → 446 MB now; Linear Algebra 270 → 1,325 MB before, 179 → 1,013 MB now.
  The console's libraries beyond the first launch: 272 → 1,330 MB before, 181 → 1,020 MB now.
  With every game opened, the libraries take 2,546 MB on the device (2,851 MB before).
- First launch on the test device (24 bundles, 1.48 GB unpacked, from cleared data; 8
  processors, a 512 MB heap with `largeHeap`): 13 to 15 s with four extractions at a time,
  against 8 to 9 s for test12's 16 zstd bundles; the Java heap peaked at about 260 MB. Five
  at a time (the first budget of 48 MiB each) took about 11 s and peaked at about 300 MB.
- Every installed file is the file of the content tree, byte for byte: 32,774 files (17,881
  `.olean` parts) with `install_emulate.py`, and the same SHA-256s on the device after
  `multigame_test.py all-games`. Two builds gave the same bundles (xz is deterministic).
- `diff_check.py`, each narrowed game against its build before the patch: no differences
  (Number Theory 64, Logic 88, Geometry 36, Program Verification 48, Linear Algebra 43
  reference solutions complete).
- On the test device: `multigame_test.py all-games`, `app_texts_test.py` (XZ for Java in the
  notices), `console_test.py imports` (the common parts installed and loaded in 13 s; the
  twelve Mathlib commands, `exact?` among them, answer as they did with `import Mathlib.Tactic`
  in test11; `import Mathlib.Tactic` and `import Mathlib` get Lean's error) and `looks` pass.
- The install's recovery, on the final build: `fail-retry` (five bundles staged when one failed;
  none left, Retry in the same process installs all 24), `interrupt`, `record-kill`,
  `rollback-kill`, `recreate`, `concurrent`, `switch`, `storage` and, from test12's zstd
  bundles, `upgrade-full` and `upgrade-interrupted` pass. (`storage` now waits for Robo's
  install to finish: with xz it takes about 8 s, longer than the test's fixed wait.)

## Progress files when Android ends the app (v0.6.0)

The menu's Export progress saves a game's progress with Android's save dialog
(`ACTION_CREATE_DOCUMENT`), and Import progress reads one with its open dialog
(`ACTION_OPEN_DOCUMENT`, the WebView's file chooser). (The website's client calls them Download
and Upload; `client/zz-progress-export-import.patch` renames them in every language, as nothing
leaves the phone.)
While such a dialog is shown, the app is in the background, and a phone that needs the memory
ends it (Lean's processes are large). Android then starts the app again and hands the dialog's
result to the new activity. The import was lost: the WebView's file-chooser callback belonged to
the old activity, so the restarted app opened the game page with no popup and nothing imported. A
progress file exported on one phone could not be imported on another (`am kill` while the open
dialog is shown reproduces it). The export had the same gap: the text to save was only in memory.

Now `MainActivity` keeps the text to export in `files/pending-export` until the save dialog
returns, and a file picked when the callback is gone is read by the app and handed to the page
once it is loaded (`window.leanOfflineImport` and the event `leanoffline-import`;
`client/import-after-restart.patch`). The game's import popup opens with the file chosen and
checked, as if it had been picked there, and the player confirms the import. Test:
`progress_files_test.py export-kill import-kill` ends the app while each dialog is shown.

Each save dialog's result takes the kept text and removes the file at once, on the main thread,
so a slow write of one export cannot remove the text a later export keeps (`progress_files_test.py
slow`, with the test hook `slowExport`). The text is kept whole or not at all (written to a
temporary file and renamed); if it is gone when the dialog returns, the empty file the dialog
created is deleted. A picked file the restarted app cannot read (e.g. larger than 16 MB) opens
the import popup with the reason.

## Progress files of several games (v0.6.0)

A progress file of the website holds the progress of one game and does not say which: the
website's client imports it into the game that is open. On the phone that lost progress: a Robo
file imported while the Set Theory Game was open replaced the Set Theory Game's progress with
Robo's worlds, which it does not have, and nothing seemed imported. And neither dialog said what
was exported or imported.

`client/zz-progress-games.patch` makes Export progress and Import progress popups of their own,
on every page (the menu of the landing page too):

- Export lists the games with any progress (a completed level or a started proof), each with a
  checkbox and its worlds and levels (e.g. "Robo (10/12 worlds, 50/70 levels)"); the checked ones
  go to one file, `{"format": "lean-offline-progress", "version": 1, "games": {"g/owner/repo":
  progress}}`, each game's progress as the website exports it. When the save dialog returns,
  `MainActivity` writes the file, reads it back and compares, and hands the result to the page
  (`window.leanOfflineExport`, event `leanoffline-export`; also after Android ended the app, as for
  imports): the popup says "Exported 2 games to the file …" with each game's worlds and levels as
  saved, or that the export was cancelled or failed and which games were not exported (and the
  name of a partial file Android could not delete). Each result carries the text the export
  wrote; a file's `exported` time tells exports apart, so a result is matched to its own export.
- "Export & Delete everything" deletes the game's progress only once its file is saved. The game
  and its progress at the export are kept in local storage with the export's time (so this also
  works after Android ended the app): when that export's result comes, the game whose progress
  was exported is deleted, whichever game is open by then, and only if its progress has not
  changed since; the popup says whether it was deleted, kept, or changed meanwhile. The deletion
  is written to local storage before the page shows it; if local storage refuses the record
  or the deletion, the popup says so and the progress stays, stored and shown (if the record
  is refused, nothing is exported).
- Import lists the file's games, each with a checkbox, what the file has and what the device has;
  a game the app does not have, or whose progress is invalid, is shown but cannot be checked. The
  checked games' progress replaces theirs (other games are not touched), is read back from local
  storage, and the popup says which games were imported, or which could not be and why. The new
  progress is written to local storage before the page shows it, so a write that fails (storage
  full) changes nothing. A file of one game (the website's, or the app's before) is taken as the
  game that has all its worlds, each with levels in the world's range, whichever game is open; if
  several games fit, the one in the file's name, and if that does not decide, the popup asks
  which game it is. A file that fits no game is not imported. A file the user picks while an
  earlier one is still being read replaces it.

`tools/progress_files_test.py` tests these flows on a device: export (all, some, cancelled, the
app ended in the save dialog, two exports with a slow write), import (all, some, the app ended in
the open dialog, a website file while another game is open, a website file with a level beyond
the game's, a file that fits several games, invalid files, an unknown game, local storage that
refuses the write), and "Export & Delete everything" (cancelled, saved, another game opened while
the file is written, the progress changed meanwhile, local storage refusing the record or the
deletion). At the end it puts the device's progress back as it was.

### The reading course and merging (v0.12.0)

`client/zzzz-progress-whole-app.patch` makes this the one progress file of the whole app:

- The reading course's notebook is in the file as the game `lean-reader`, in the reader's own
  format. The popups list it first, under its name on the landing page
  (`readingCourse.name`: "Tutorial"), with its completed lessons. The format's version stays 1;
  an app before 0.12.0 lists the course in such a file as a game it does not have, and imports
  the others. The reader's own files (format `lean-reader`) are imported as well.
- The reader has no export or import dialogs of its own any more. Its settings link to the landing page
  with `?progress=export` or `?progress=import`, which opens the popup
  (`state/requested-popup.ts` removes the parameter before the client reads the URL).
- The notebook's rules (validation, merging, counting) are in `reading/ui/notebook.js`, which
  the reader loads as a script and the client imports together with `course.json` when a popup
  or file needs them, so that there is one definition of them (`state/reader-progress.ts`).
- Import has the checkbox "Merge with my existing progress", on each time the popup opens. A
  merged game has the levels of both sides; of two versions of a level, a completed one is kept
  before a started one before an empty one, and this device's if they are equal
  (`mergeGameProgress`). Inventories are united, settings stay this device's. Importing the
  same file twice changes nothing more. Without merging, the file's progress replaces that of
  the checked games, as before; the course keeps this device's language.
- The notebook and the games are stored one after the other, so the popup reports them apart if
  local storage refuses one. A reader page that is open in another tab meanwhile compares the
  stored notebook with the one it knows before it saves, and reads it again if it changed,
  instead of undoing the import. (Browsers may run two tabs in separate processes, where a
  change takes a moment to arrive; within that moment the later write wins.)
- If local storage is full, the reader's unsaved work is only in its page. Its Export progress
  then writes a file of the same format itself, with this work and the stored games.

`web/tests/browser-progress.mjs` tests this in a packaged web bundle, with Android's bridge
simulated; `tools/progress_files_test.py merge` tests it on a device.

### Lessons and levels in the console, past sessions, and Back (v0.13.0)

**Opening code.** A page asks the console for a session with `askToOpen`
(`console/src/sessions.js`): where it was opened from (address and title) and the code (imports,
commands, the game whose libraries it needs), in local storage, which all pages of the app share.
Then it goes to the console, which takes the request once. The console page bundles the module;
the client and the reading course import it as `/console-sessions.js` (`scripts/apk-inputs.sh`,
`web/package.py`). The console keeps the session it had, opens the new one with the request
`open`, and Lean checks its commands at once. Commands marked `setup` are the code before the
lesson's or level's own: they are folded, and only their errors are shown.

**A level's code** is made at build time by `content/console_levels.py`, for all levels of a game
in one file, `/console-levels/OWNER/REPO.json`: the imports of the level's file, its code before
the `Statement` without the game's own commands and hints, and the statement as a theorem (an
`example` if it has no name, or one that a library has already). The client adds the steps of
the proof, and a command that was typed but not run as a comment. So the finished proof of a
level is accepted in the console as in the game. `tools/check_console_levels.py` checks that with
Lean for the games' own solutions. What the game alone does stays in the game: the console does
not restrict tactics and theorems to the inventory.

The games' modules are all named `Game…`, so a session keeps the game it needs
(`session.game`), and its Lean has that game's libraries instead of the console's own.
Changing the imports in the dialog can go back to those.

**Sessions.** The engine has the current session, as before. The page keeps the ones before it
in local storage (`lean-console-history-v1`): at most 200, and at most a million characters, the
newest first, each with its times, its origin and Lean's answers (shortened). Opening one puts
the current one into the history. If storage is full the oldest go first, so that progress in the
games has space; if not even the newest fits, the history stays as it was and the page asks before
the current session is lost. The same code with the same answers is kept once. A session opened
from the history waits for Continue, as a restored one does.

In a progress file they are the entry `lean-console` of `games`, `{format, version, sessions}`; an
app before 0.13.0 lists it as a game that it does not have. The client reads the current session
with `GET /api/console`. Merging joins both lists, sorted by time: of a session on both sides the
newer version stays. The session that is open stays open. Without merging, the file's sessions
replace all here, the current one included (`POST /api/console/clear`).

**Back.** Android's Back asked the WebView's history, and closed the app where there was none,
which was nearly everywhere: the client replaces its address instead of adding to the history. Now
the activity calls `window.leanOfflineBack()` (`Back.kt`), which each page defines: it closes what
is open over the page, or goes one level up, and returns false if there is no such level. Then the
console and the documentation close, the main activity shows the list of games, and from there
the app goes to the background (`moveTaskToBack`). A page that does not answer within three
seconds counts as false, so that Back works on a page that hangs. From Android 13 on this is an
`OnBackInvokedCallback`, before that `onBackPressed`.

**Places.** The list of games keeps the game at its top and how far it is scrolled, not the
scroll position alone, as covers that load later move the games below them
(`useLandingScroll.ts`). The reading course keeps the position and the open chapters of its main
page (`lean-reader-view`). In a browser, the console is a page of its own: a lesson and a level
restore their place, and a level what is typed but not entered (the input line and a step edited
in place), from session storage. In the app these pages stay behind the console. Android can end
the app meanwhile, which only local storage outlives: there it is kept until the page is seen
again.

`web/tests/browser-navigation.mjs` tests these ways in a packaged web bundle, with the phone's
layout and calls of `leanOfflineBack` as Android makes them. The activities themselves need a
device.

## Checking a published APK (v0.6.1)

The unsigned APK is reproducible ("Building with Nix"), but a signature cannot be: only the key's
owner can make it. F-Droid's answer for apps signed by their developers is to copy the published
APK's signature onto one's own unsigned build and check that the result verifies (apksigcopier);
then the published APK is exactly the build plus the signature. `nix run .#verify -- APK` does
that (BUILDING.md, "Checking a published APK"), and prints the signing certificate's SHA-256 to
compare with the one in README.md: that the APK is the build and that it is the developer's are
two separate checks. An APK whose signature does not verify is refused before any comparison
(a file outside what the signature covers would otherwise pass the comparison of contents), and
so is an archive that names a file twice, which a reader could take either copy of
(`tools/compare_apk_contents_test.py`).

v0.6.0 does not pass it. `apksigner sign` (build-tools 35) added a v1 (JAR) signature
(`META-INF/LEANOFFL.SF`, `.RSA`, `MANIFEST.MF`) and redid the archive's alignment: every entry
after `classes.dex` moved by 4 bytes. Neither apksigcopier nor its documented remedy for
build-tools 35 (padding the unsigned APK like apksigner, `zipalign.py --pad-like-apksigner`, page
sizes 4, 16 and 64) reproduces that layout. Its contents do match: all 524 files of the build,
byte for byte, plus the three v1 files (`nix/compare-apk-contents.py`; `verify` reports this as
CONTENTS MATCH).

Since v0.6.1 `nix run .#sign` signs with `--v1-signing-enabled false --v4-signing-enabled false
--alignment-preserved` (the app needs Android 10, which checks v2 and later signatures; the key is
the same, so it installs over earlier versions), and checks the result with `apksigcopier compare`.
With a throwaway key on the v0.6.0 build: the signed APK is the unsigned one plus a 4,680-byte v3
signing block, `apksigcopier compare` passes, and `apksigcopier copy` makes the signed APK byte
for byte from the unsigned one.

On a fresh x86_64 machine (Debian 12, 26 cores, 104 GB, an empty Nix store, Nix 2.36.1 from the
official installer with flakes enabled) the final tree of v0.6.1's changes built with
`nix build .` in 1 h 20 min, to the same store path as on the machine that signed it, and
`nix run .#verify` on the signed APK said MATCH with the release certificate.

## Texts of the games (v0.6.1)

**Truth tables in Knights and Knaves.** The client (remark-math 6, KaTeX 0.19.1) showed the
game's truth tables garbled: a header over the text above, rows far apart, a column below the
table. They are inline math (`$` lines around an array) with rows ending in `\\\\\\\\` in the Lean
string, `\\\\` in the text, which KaTeX reads as two row breaks; four docstrings wrote even
`\\begin` doubled, a KaTeX error in red. A scan of every math block of the 11 games with the
client's versions (690 blocks) found such problems only there (19 blocks).
`content/patches/KnightsAndKnaves-Lean4Game/truth-tables.patch` rewrites all 30 tables of the game
to display math (`$$` lines) with single row breaks. A translation key holds math as one
placeholder (`§n`, filled from the game's text), so the keys do not change and every language
shows the fixed tables. On a phone a table of five columns is wider than the text; display math
was cut off at the right, and `client/wide-math.patch` makes it scroll sideways, as code blocks
do.

The tables' horizontal lines were missing in every game: rehype-katex renders with its own KaTeX
0.16, while the client loads the stylesheet of its KaTeX 0.19.1, which renamed the classes of
`\hline` (`hline` to `katex-hline`) and of over- and underlines, so they had no style.
`client/zz-single-katex.patch` makes rehype-katex use the client's KaTeX (an npm override), the
version the scans above used.

**Solutions in the Logic game.** The conclusions of the Logic game show solutions to copy. Of
their 43 code blocks, checked with `tools/check_level.py` as pasted, 19 did not complete the level:
10 named the hypotheses `h₁`, `h₂`, ... where the levels (also upstream) have `h1`, `h2`, ...; one
used `P`, `Q` where the level has `C`, `D`; 7 listed several alternatives in one block, so that
pasting it fails after the first (no goals); 4 were terms without `exact`. Two patches
(`content/patches/lean4game-logic/`): `hypothesis-names.patch` names the hypotheses as the levels
do, also in the texts around (IffIntro 5, ImpIntro 4 to 6, NotIntro 5, OrIntro 3's
description); `pasteable-solutions.patch` keeps the first alternative of a block as code and makes
the others comments, and puts `exact` before terms. Now every block completes its level, and so
does every commented alternative on its own; the one block left is NotIntro 2's list of types,
which is not a proof. Only code changes, so again no translation key does.

**Russian and Ukrainian.** IffIntro 5 and 6 of the Logic game are rounds of the board game *The
Resistance*; the catalogs now play *Mafia* («Мафия», «Мафія»), the party game with two hidden
teams that players there know (who plays for the civilians, who for the mafia). The Russian
OrIntro 5 (the cake, the refund) is a poem. `tools/i18n_tool.py check` no longer counts a
single backslash ending a line (a hard line break) as a backslash copied from the template, so a
translation may break lines where the English does not.

## The inventory's arrow inserts the shortest name (v0.6.1)

The arrow beside a theorem in the inventory inserted its full name, e.g. `GameLogic.or_inl`,
where the level opens `GameLogic` and `or_inl` is what a player writes. The client inserts the
theorem's `insert` text if it has one, else its name. `content/short_names.lean`, run by
`pack_game.py` in each built game, finds for every level and every theorem of its inventory the
shortest suffix of the name that Lean resolves, in the level's scope (namespace, `open`s; the
game server checks proofs in it), to that theorem and nothing else, and that is not a name of
the level's statement or `variable`s (a hypothesis would shadow it); `pack_game.py` writes it into
the level's data as the theorem's `insert`. It runs in the game's whole environment, which has
every declaration of a level's document and maybe more; the level's module is the main module,
so that its private declarations count. A name is used only if none of the names Lean looks up
for it (under each enclosing namespace, at the root, in each opened namespace) is an alias: an
`export` after the level could make a lookup succeed here that finds nothing at the level, and
a later lookup could find another declaration there. Without aliases, each lookup at the level
finds a part of what it finds here, and the theorem itself, so a name that is the theorem and
nothing else here is so at the level. Names that two open namespaces share keep their
namespace: Robo's `Set.subset_iff` and `Finset.subset_iff`, which the inventory already shows
by their full names. `tools/short_names_test.py` tests ambiguity, private declarations, aliases
and shadowing on a small environment. The file is parsed after `import Game`, with the game's
notations: NumberTheoryGame's `(mod` token broke a binder named `module`.

## Every level's inventory offers what the level uses (v0.6.2)

Knights and Knaves' Propositional Knights and Knaves 3 tells the player to rewrite with
`iff_iff_and_or_not_and_not.symm`, a theorem the game's inventory does not have. Written so, it
works: the game server checks a theorem against the inventory only if the name resolves to a
constant without fields (`GameServer/Runner.lean`), and `X.symm` does not. Written without the
field, it fails ("not available in this game"), and the player does not find it in the
inventory either.

`tools/inventory_audit.py` looks for this in every level of every game: the names of its
reference solution and of the code in its introduction and hints (`…`; commented-out hints are
skipped), resolved by `tools/inventory_audit.lean` in the level's scope in the installed game,
like `content/short_names.lean`. A theorem is missing if the game's inventory does not have it,
or has it locked (a later level introduces it) or disabled at the level. Names the level's
binders bind (not the names in their types) and its tactics are skipped. Of 23 findings in
v0.6.1, 15 were real, in three games; they are fixed by patches
(`content/patches/REPO/inventory.patch`):

- Knights and Knaves: a documented `iff_iff_and_or_not_and_not` from Propositional Knights and
  Knaves 3 on; `not_false` from DSL 10 on, the level whose text first tells the player to use
  it (it came with DSL 11).
- Vector Calculus: `mul_eq_zero` from Optimization Arena 5 on, and `continuous_const`,
  `continuous_id` and `Continuous.intervalIntegrable` from Double Integral Valley 3 on, which
  its reference solution needs for `intervalIntegral.integral_sub`. Their docs follow the
  game's own, with an example checked in the game.
- Linear Algebra: `inner_smul_right_v`, `inner_add_right_v`, `left_smul_ortho` and
  `ortho_swap`, which hints of Inner Product World 3, 5 and 7 tell the player to use. Where the
  levels open both `Set` and `Finset`, `union_subset` and `subset_insert` resolve to the Set
  and the Finset theorem, and the game server rejects the Finset one, so the hints'
  `union_subset hs ht` failed; the hints and the inventory now name `Set.union_subset` and
  `Set.subset_insert`, as the game already names `Finset.subset_union_left`. The inventory's
  `inner_smul_left` is the game's theorem `LinearAlgebraGame.inner_smul_left`, but its doc,
  Inner Product World 3's introduction and the hints of levels 3 and 6 told the player to write
  the class field `InnerProductSpace_v.inner_smul_left`, which the game server rejects; they
  name the theorem.

Only code changes in the existing texts, so their translation keys stay; the new docs are
translated in every language of the game. The other 8 findings are fine (a tactic mentioned in
a text, the theorem a level proves, the goal of a later level) and listed with the reason in
`tools/inventory_exceptions.json`; the audit fails on a finding that is not listed, and on a
listed one that no longer occurs.

The levels whose reference solution does not complete upstream (`tools/level_fixtures.json`)
were read for the same problem in their hints. Linear Algebra's Inner Product World 6 had it:
its hints lead step by step to the last one, `grind` (marked TODO upstream), which the level
does not allow, and no hint was given for it. `last-step-hint.patch` ends the proof with
`simp`, as the fixture does, with a hint "Try `simp`" (a translation key every catalog has). In
the other levels the hints point to a step that works (Knights and Knaves' DSL 4 says to type
`∨`, Set Theory 9 suggests `knight_or_knave`), or there are none for the step.

## Reviewed texts and hints of five games (v0.9.2)

The three games with machine-drafted catalogs (Abstract Algebra, The Quantum Computing Game,
Quantum Game) are translated anew from the English, in context and with a glossary per
language; Astra 6.3 Ultra reviewed every catalog. Its reviews also found English that says more
than the Lean statements prove, and levels without any hint. Upstream texts are not edited in
the catalogs: each of five games has an app patch, `content/patches/REPO/course-guidance.patch`
(Physics: after `app-integration.patch`; Microeconomics: one patch after `lean-4.36.patch`), so
the corrected English becomes the translation key and every language follows it.

- Quantum Game: a theorem that does not exist (Probability 3), doubled backslashes in doc
  comments, a Symbols tab the app's client does not have, the zero vector called |0⟩,
  assumptions of syndromes and recovery, and hints in Probability 8, MPS II 2, Stabilizer 6
  and 8.
- The Quantum Computing Game: 39 texts, among them Interferometer 16 (the detector difference
  is four times Re⟨u|v⟩; fringe visibility is |⟨u|v⟩|) and BB84's error rate.
- Abstract Algebra: hints in the 29 levels that had none and between the steps of long proofs.
  In Inverse Semigroup 8 the two goals are equal up to swapping `a` and `b`; the matcher shows
  one branch's hints in both, so one shared sequence with interpolated names serves both.
- Physics: the subtitle, the introduction, and Uniform Motion 2; the patch replaces the app
  override of its inventory sentence. The hints give one-line `have` commands and explain how
  to put each Uniform Motion 4 bullet and its tactic on the same line.
- Microeconomics: three wrong hints (PB7, PB9, Choice 4), staged hints in PB8, strict hints
  before `by_cases`. PB7's and PB9's reference proofs change in their case splitting. PB2
  splits with `rcases` (introduced there; `cases` in PB4), and PB8 follows its hinted
  `rcases` path. Choice 4 opens `Classical` in the level file and proves the induction with
  `revert hS`, `refine Finset.induction_on S ?_ ?_` and named `intro`s, with hints at each main
  decision, including both comparison branches.

A changed text is a new key. The previous translation of its old text was the starting point,
and the reviews checked that a kept wording says what the new English says. Hints after a
named fact interpolate the player's name (`{h}`); a hint that should stop showing once the
proof state changes is `(strict := true)`.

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
run.

## The iPhone version (December 2026)

The [feasibility note](research/ios-feasibility-2026-12-26.md) left memory and addresses as the
open risks. [ios/README.md](ios/README.md) describes the result; these are the reasons behind it.

- **Lean in the app's process.** iOS lets no app start a program. `ios/lean/LeanOfflineWorker.lean`
  calls Lean's file worker with streams of the app. Between two workers the app waits until no
  task is left, resets the interpreter and ends Lean's task manager. Deleting the task manager
  while tasks were waiting had crashed (`deactivate_promise` after `del_task_manager`) and leaked
  95 MB at every second or third stop.
- **C code instead of a cross-built Lean.** `nix/lean-c.nix` takes the C code that Lean's own
  compiler writes for the pinned version, so that the Mac needs only Xcode, Ninja and Python.
- **Images of the libraries.** An `.olean` file records the address it is mapped at. The app
  joins the files of each bundle, corrects their pointers for a free address and maps the result
  read-only. After a game, 28 to 80 MB remained in use in the tests on Linux.
- **Inputs from a release.** The games and Mathlib take hours to build and gigabytes of disk,
  more than a hosted Mac has. Linux packs them (`nix build .#ios-inputs`), and the Mac's build
  downloads them by hash.
- **One language for the shell.** `ios/app/main.mm` is Objective-C++, compiled by the same script
  as the engine, so there is no Xcode project.

Checked on Linux: the engine with the levels' reference proofs, the console, endless loops, 9000
starts and stops, moved and interrupted unpacking, and a walk through the pages in WebKitGTK.
The first complete build on GitHub's Mac (Xcode 26.6, 2026-12-27) took 10 minutes. The same walk
worked in the simulator (iOS 26.5) up to its last check, which failed by a mistake of the test.
A real iPhone has not been tried.

## Milestones

- **M0 — plan approved** by both reviewers (this document).
- **M1 — first APK (partial features):** Natural Number Game (NNG4, Lean v4.36.0)
  fully offline with real Lean checking, upstream lean4game client with all its UI
  languages and NNG4's translations (de, en, fr, it, ko, pt-BR, ru, uk, zh), save
  export/import through Android's document picker. arm64-v8a only. Delivered as a
  download URL for testing on the user's phone.
- **M2 — feedback round + more games:** incorporate feedback; add more lean4game
  games, grouped by Lean version family (bundle one engine per family only when
  migration is unreasonable); catalog with tested status per game.
- **M3 — Lean console (REPL) and scratchpad:** stateful console on the same engine, through
  Lean's language server; header: Lean only or Mathlib (see "Lean console (M3): design").
  The console is done ("Lean console: implementation"); the scratchpad is next.
- **M4 — Learning library:** offline HTML books (Lean reference manual, TPIL, FPIL,
  MIL, València course PDF/HTML), local search, "try in console" links.
- **M5 — Projects:** import/export `.lean` files and project ZIPs via SAF, multi-file
  checking against installed libraries, precise unavailable-dependency reports.
- **M6 — release hardening:** process death/restart tests, full-catalog level
  checks with reference solutions, size/memory measurements, license notices.

## Repository layout

```
android/   Gradle project (Kotlin, Compose shell, WebView game host, engine service)
engine/    scripts + patches: cross-compile Lean for Android
content/   scripts: build games, collect olean closures, pack assets, catalog
client/    build-client.sh and the patch for the lean4game client
console/   the Lean console's page and build-console.sh
ios/       the iPhone version: engine, app, its pages' scripts, tests
scripts/   build-apk.sh: assemble the APK (apk-inputs.sh, Gradle, check-apk.sh)
tools/     tests and gates (device, differential checks), source archive
flake.nix  the Nix build (`nix build .`) for x86_64 and aarch64 Linux hosts
nix/       its derivations, pinned sources and hashes
```

Large artifacts (toolchains, build trees, oleans, APKs) are never committed.
