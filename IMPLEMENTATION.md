# Lean Offline for Android — implementation plan

Companion to [PLAN.md](PLAN.md) (requirements and research). This file is the
engineering plan we execute against. Status: **M1 delivered for user testing (v0.1.0)**.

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
- **M3 — Lean console (REPL) and scratchpad:** stateful console on the same engine
  (community `repl` or LSP-based), environment selector (core / Mathlib / game).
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
client/    scripts + small patches for the lean4game client build
```

Large artifacts (toolchains, build trees, oleans, APKs) are never committed.
