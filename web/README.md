# Standalone desktop browser build

This is a browser-only port. A static HTTP server serves files; Lean runs in a Web
Worker on the user's computer. There is no Lean process, Node API, Android bridge,
CDN or remote proof-checking service at runtime.

This port is experimental. The default `web` target includes **22 games and
1,772 levels**. The smaller `web-nng4` target contains the Natural Number Game.

The [Lean reading course](../reading/README.md) ("Tutorial") appears before the
games. Its 105 core lessons, four optional proof-reading lessons and 252
exercises use the same offline content as Android. They introduce the language
through reading, code choices and small completions, with explanations and
progressive hints. This part opens without starting the WebAssembly engine. The
games check proofs with Lean; the reader grades its bundled questions and
accepted fragments.

The additions from the December HHU catalog comparison are Probability Game,
Real Analysis and the Verbose Lean edition of Reintroduction to Proofs. See
[the source and adaptation report](../research/hhu-catalog-2026-12-24.md).
The probability boards are worked examples in this edition; their original
drag-and-drop interface is not included.

The two courses authored for Lean Offline share their lessons and proof goals
across Android and the web.

- [Game Theory](../courses/game-theory.md) has 83 levels in 19 worlds. Start
  with two firms deciding whether to cooperate, then explore mixed strategies,
  bargaining, private information and auctions. The capstone shows how a fixed
  point yields equilibrium in a two-action game. Two bonus worlds examine
  winning strategies in finite and infinite games.
- [Bitcoin Consensus](../courses/bitcoin-consensus.md) has 82 levels in 16 worlds.
  Follow a payment from bytes and Script to selected mainnet rules for blocks
  and competing chains. The examples use Bitcoin Core v28.0 as a reference.
  They state which checks and inputs are supplied and cannot validate real
  payments or establish full agreement with Bitcoin Core.

Both courses assume basic Lean and no previous study of the subject. Lessons
introduce new notation and functions with examples; the opening worlds include
worked payoff and little-endian byte tables. Conceptual hints appear at each
authored proof checkpoint. Further hints reveal a method and then a concrete
next command, with the student's variable names. The sources and translations
are shared with Android.

## Verification status

Desktop Chromium 159 tests used a plain static server. They include earlier
nested-URL checks and course checks at the root URL.

- Desktop catalog, cover images, game page, hash navigation and shared-memory isolation.
- All 19 catalog tiles and covers, group placement and desktop two-column layout.
  The original eleven games have earlier one-level proof smoke tests. For the algebra
  and two quantum courses, first/last-level checks passed 46 references across 23 worlds, with
  empty/invalid proofs checked in each world and only local network requests.
  Native Lean separately passed every one of their 233 references.
- Physics, Three-Valued Semantics and Microeconomics add 77 levels. All 77 references
  pass native checks; all 77 browser references pass with world-start negative checks
  and revisits. The finite-menu existence reference uses a flatter induction to stay
  within the browser's WebAssembly stack depth. Very deeply nested player proofs
  can still reach that limit. All 27 additional language dictionaries and translated
  inventory category selections were checked. See the
  [0.8.0 validation record](../research/physics-semantics-microeconomics-validation-2026-12-20.json).
- Game Theory and Bitcoin Consensus add 165 levels across 35 worlds. All 165
  reference proofs pass native and browser checks. Browser tests check empty
  and invalid proofs at every world start and revisit the first exercise; native
  tests check those negative cases at every level. The Bitcoin 175-byte message
  reference uses symbolic field lengths to stay within the browser call stack.
  A manually entered byte-by-byte `rfl` can still reach that limit. See the
  [0.9.0 implementation report](../research/game-theory-bitcoin-implementation-2026-12-20.md).
- The 0.9.1 teaching revision checks all 535 authored hint checkpoints and 4,878
  localized variants, including renamed binders. Both full game replays pass.
  Actual English, Russian and Ukrainian UI tests pass 84 individual hint reveals,
  failed-command recovery, saved help and translated table layout. The shared
  table styling also fits the signed APK's mobile client in Chromium. See the
  [teaching release record](../research/course-teaching-release-2026-12-20.md)
  for the package comparison, limits and remaining high memory consumption.
- Inventory categories fall back to an available category when switching games.
  The shared-client regression covers the Game Theory-to-Bitcoin transition.
- Real Lean 4.36: initial goals, rejection of a wrong proof, and completed proofs in
  NNG Tutorial levels 1 and 2, using `Game.checkProof` and the same packed libraries
  as Android. Native Lean also completes Tutorial/1 with these libraries.
- Submitting `rfl` through the desktop interface completes the level and saves progress.
- Clicking code or monospaced goal text copies it, preserving selections and controls;
  the browser copy command handles denied asynchronous clipboard writes.
- Real console evaluation, definitions across commands, Undo, Stop, reload without
  replay and explicit Continue.
- Unit tests cover UTF-8 transport, thread rings, API paths, result normalization,
  packing, engine/library compatibility and saved-console replay.

Full parity across all 1,772 levels and other browsers has not been verified.

### Memory and library storage

The new Abstract Algebra course was also measured in fresh Chromium 159 processes:
TutorialWorld/1's first completed proof took **42.8 s with empty caches** and **18.9 s
with populated caches**. Sampled renderer RSS was **3.06 / 3.32 GiB** respectively.
Separate QIGame validation continued during these runs, so timings are observations,
not isolated benchmark guarantees; RSS samples are not captured allocation peaks.
The raw reports are in `research/abstract-algebra-browser-memory*-2026-12-20.json`.
Caching helps startup, while course imports still require substantial RAM.

The first Physics reference was also sampled in a fresh, dedicated Chromium profile:
about **4.1 GiB** renderer RSS after GC, with **66.7 / 36.8 s** for its first and second
starts. Two independent proof replays were active during this measurement; these
timings are not a controlled comparison with the algebra samples. Memory remains
substantial and this sample is not a peak or upper bound. `browser-memory.mjs`
accepts `--case-file=CASE.json`, an object from `catalog-cases.py`, to profile another course.

Library files are read from a content-addressed browser disk cache (OPFS). Only
packs actually read by Lean are fetched, checked and streamed to disk. The virtual
filesystem retains metadata and one 1 MiB read buffer, instead of every library's
contents. Common packs are shared between games, console sessions and tabs. The
cache works offline from the bundled files; no external service is involved.

The generated loader also avoids duplicate aliases for Lean exports and unused
dynamic-linking globals, caches symbol indices, creates threads on demand and
retains at most one idle thread. Function-table ordering is preserved for native
symbol lookup across threads. Old diagnostic versions are discarded. A transport
worker owns the shared engine buffer; the page holds a message port. On stop,
the engine owner requests termination of its pthreads and I/O workers before a
replacement starts, with a two-second fallback. An acknowledgment confirms those
requests were issued; it does not guarantee prompt reclamation of process RSS.

In the same Chromium 159 setup, the Nix NNG sample's Tutorial/1 with `rfl` reduced
settled renderer RSS from **5.89 GiB to about 2.9 GiB** (about 50%). This is a Linux
process measurement
after a real proof and garbage collection; Chrome's task-manager figures may
differ. The WebAssembly heap still accounts for about 1.3 GiB, and larger levels
can require more. The full-catalog browser check reached **5.8 GiB** while loading
the larger Mathlib-based games. There is no universal 3 GiB limit. The NNG sample's
library cache uses roughly 1.1 GB of disk space. These figures describe those tests,
not a maximum for every level.
Three consecutive engine starts also finish at about 2.9 GiB without forced page
garbage collection.

### Startup investigation

Instrumented NNG Tutorial/1 runs on the same Chromium 159 machine measured:

| Phase | Empty library disk cache | Populated library disk cache |
| --- | ---: | ---: |
| Wasm fetch and instantiation | 1.5 s | 1.3 s |
| Complete worker startup, including filesystem setup | 3.6 s | 3.8 s |
| First completed proof, from the start | 49.7 s | 23.1 s |

The filesystem serviced about 26,000 reads and delivered 1.0 GiB during that first
check. Time inside its read handler fell from 27.1 s to 3.2 s with cached libraries.
These are individual instrumented runs, with overlapping phases; another cached
run took 36.7 s under different load. Reusing that engine for Tutorial/2 took 4.4 s.

The catalog's 79 NNG levels have 77 distinct direct-import lists. The current engine
reuses a worker only for identical imports, so most level transitions restart it.
Lean's stock file worker deliberately requests a process restart when imports
change (`setupImports` in Lean 4.36's `Server/FileWorker.lean`). A substantial
improvement needs a persistent import/environment cache with correct per-level
visibility; simply disabling that restart guard or importing all future levels
would risk changing the checker behavior. Allowing draft text while Lean starts
now lets the player type immediately, independently of actual checker startup.
Execute and Enter remain blocked until the initial goals arrive. That result
preserves the draft; checking a submitted command still locks the editor normally.

The retained disk-write optimization combines small decompressor chunks into
1 MiB writes. It keeps atomic OPFS publication, checks the full decompressed size
before publishing, and aborts failed writes. It never buffers an entire raw pack.
Two runs on a 24 MiB core pack measured 379–551 ms with direct streaming versus
204–265 ms with batching. A subsequent paired cold-cache Tutorial/1 check measured
85.5 s before versus 46.1 s after, with time inside library reads falling from
52.5 s to 19.4 s. Both loaded the same 62 packs and checked the same proof.
Host and disk load vary considerably, as the earlier measurements show; these
are observed runs, not guaranteed startup times. The Lean heap and settled RAM
remain approximately the same.

Engine files now live under a digest of both `lean.js` and `lean.wasm`.
The bundled server allows long-lived HTTP caching only for these immutable engine
URLs; manifests, HTML and mutable files still use `no-store`. A glue-only update
changes the URL even when the Lean revision is unchanged, and fixed Nix timestamps
cannot cause a stale engine. The console and pthreads use the same versioned URL.
This enables browser engine/code caching on repeat loads; imports still dominate
startup. Three real worker starts fetched each engine file only once. Compiled-code
reuse depends on browser policy and was not measured separately. See
[V8's code-caching guidance](https://v8.dev/blog/wasm-code-caching).

Further startup work should target importing libraries and creating the Lean
environment. Preparing the exact next level while the player reads retains that
environment's RAM, so only one should be kept active.

For larger RAM reductions, investigate the native symbol lookup/export machinery
and the amount of core IR loaded. A wasm32 build would also require a matching new
library/toolchain build and compatibility checks. These remain proposals, not
measured improvements. Core IR cannot simply be omitted: the pinned interpreter's
native symbol lookup also consults IR declarations.

## Build

### With Nix

On x86_64 or aarch64 Linux, build the smaller Natural Number Game bundle:

```sh
nix build .#web-nng4 -o result-web
nix run .#web-nng4 -- --port 8000
# Open http://localhost:8000/
```

`nix build .#web -o result-web` includes the full game catalog. `web-with-docs`
also includes the offline documentation, and doc-gen4's and MathJax's license
texts in its `notices.txt`. The `web` and `web-nng4` apps only run
the static HTTP server. You can copy the complete output directory to another
computer and use any suitable static server there, without Nix installed.

The flake fetches sources and npm packages by hash. Engine compilation and bundle
assembly run in the Nix sandbox without network access; the existing pinned Lean
toolchain and game builds are shared with Android. Emscripten/LLVM are pinned by
`flake.lock`; the browser's libuv 1.48.0 source is pinned separately in
`nix/web-sources.json`. This build does not need the Android SDK or NDK.

Individual targets are `web-engine`, `web-client`, `web-credits`, and `web-tests`.
Run `nix build .#web-tests` for the unit tests; `nix flake check` includes them too.
The Android APK remains the default package.

### Without Nix

Use Linux, Python 3.11+, Node 20+, the native Lean **v4.36.0** release toolchain, and
Emscripten (the port is being tested with 6.0.9). CMake, Make, Git, curl and a native
C compiler are also needed. The full engine/content build is substantial; use a
machine with at least the resources described in [BUILDING.md](../BUILDING.md).
Sources and packages are downloaded during the build, never by the finished app.

```sh
# Start with a new client checkout; keep it separate from the Android client.
web/build-client.sh build/desktop-client
console/build-console.sh build/desktop-client build/desktop-console

LEAN_HOST_TOOLCHAIN=/path/to/lean-4.36.0 JOBS=2 engine/build-lean-web.sh

# The content tree is shared with Android; no wasm32 oleans or other Lean version.
# --game NNG4 is useful for an initial, smaller catalog. Omit it for all games.
PATH=/path/to/lean-4.36.0/bin:$PATH python3 content/build_game.py \
  --src build/desktop-games --out build/desktop-content --game NNG4

python3 web/make-notices.py --client build/desktop-client \
  --engine-build build/engine-web --games-src build/desktop-games \
  --emscripten /path/to/emsdk/upstream/emscripten --out build/desktop-credits

python3 web/package.py --client build/desktop-client/client/dist \
  --engine build/engine-web/out --content build/desktop-content \
  --console build/desktop-console --credits build/desktop-credits \
  --out build/standalone
```

Use an empty output directory for packaging. `--docs build/docs` includes the
optional documentation produced by the existing docgen build. The engine and all
libraries must have exactly the same Lean commit; packaging checks it. The engine
uses wasm64 and GMP to retain the native release's 64-bit library format. All
library declarations and game-specific checking code come from the existing content
build; the port calls `Game.checkProof` through a Lean file worker.

## Run locally

```sh
python3 build/standalone/serve.py build/standalone
# Open http://localhost:8000/
```

Any ordinary static server works, including `python3 -m http.server` in the output
directory. Use a recent desktop browser with WebAssembly Memory64, shared memory,
module service workers, gzip DecompressionStream, Web Locks and OPFS read-only
synchronous access handles. Chromium in a normal window is the validated target, and
the read-only access handles, which let several tabs share the library cache, are
Chromium-only so far; the start errors recommend a Chromium-based browser. Private
browsing may restrict the required storage. Opening `index.html`
as a `file://` URL does not work: browsers
restrict workers and service workers there. No internet connection is needed when
serving the complete directory from localhost.

Progress and console history are stored in the browser's storage for that origin.
Keep the same hostname and port to keep using that progress, or export it before
switching origins: one file holds the reading course and the games. The library
disk cache belongs to the same origin; clearing site data deletes both progress and
cached libraries. The cache is rebuilt from the bundle when needed.

Known limitation: this release does not prune old library packs. The disk cache
(`lean-library-cache-v1` in the origin's private file system) keeps every
decompressed pack ever loaded, and all bundles served from one origin share it, so it
grows with each release that changes a game, the toolchain or a library (about
1.1 GB for NNG alone). Reclaiming the space means clearing the site's data, which also
deletes progress: export progress first.

Saved console commands require
Continue before running again, because commands can execute code.

## Static hosting later

Navigation uses hashes (`index.html#/g/...`), and local assets use relative URLs.
The service worker adds the isolation headers required for shared memory, including
on static hosts that cannot set response headers; responses that already carry them,
as from `serve.py`, pass unchanged. It answers `/api/` paths that are not bundled
files itself, so no proof-API request reaches the host. The first visit reloads once.
Hosts such as GitHub Pages let browsers cache files for minutes. `runtime.json` is
therefore always revalidated, and the runtime adds its `contentVersion` (a digest of
levels, sources, images, credits and the docs index) to the URLs of these files and
the About page's notices link, as library packs carry their digests and the engine
its directory. The interface builds the URLs of game images (covers, world images,
Markdown images) from the manifest that its page read, so a tab of an earlier release
keeps requesting the URLs of its release after another tab loads a new one, also when
the service worker restarts in between. That keeps cached copies apart; it cannot
bring back a file that the host has since replaced or removed, which a browser that
has not cached it receives in its new form or as a 404. For other `/api/` files the
service worker uses the manifest that the requesting page read, while it runs, and
otherwise its latest one. Static runtime
scripts (`boot.mjs`, `runtime/`) and `index.html` have no version yet.
A `.nojekyll` file is included for GitHub Pages. No deployment is configured or run.
The current `lean.wasm` is about 131 MiB. Check per-file and total-site limits and
adapt the engine packaging before a Pages release.

## Validation

```sh
node --test web/tests/*.test.mjs
python3 -m unittest discover -s web/tests -p '*_test.py'
```

With a dedicated Chromium profile (`--user-data-dir=/tmp/lean-browser-test`)
running with `--remote-debugging-port=9222`, run
`node web/tests/browser-smoke.mjs http://localhost:8000/` to check actual NNG
proofs through the browser API, or add `--ui-only` to check the catalog and game page alone. `--ui-proof` also
submits a tactic through the desktop interface and checks saved progress.
`node web/tests/browser-console.mjs http://localhost:8000/` exercises the real console.
The smoke, catalog, console and course-hint tests open `about:blank`, start recording,
and only then open the bundle. They fail on any request to another origin by the page
or by a worker that DevTools attaches: dedicated workers (Lean's, its library and
transport workers, pthreads) and service or shared workers, each paused until its
requests are recorded (`web/tests/cdp-requests.mjs`). They also fail if a worker ran
without being observed, even if it has ended since, or if a DevTools connection of the
recording closed. Requests outside DevTools' Network domain, such as
a browser's own update or safe-browsing traffic, are not covered. This recording has
unit tests against a scripted DevTools endpoint but has not yet run in Chromium; the
browser results recorded above predate it and observed the page's own requests only.
Add `--clipboard --ui-only` to `browser-smoke.mjs` to check native clipboard writes,
multiline code, goal text, the brief Copied message and its timer, selection/control
exclusions and the copy-command fallback.
Add `--ui-proof-only --startup-draft` to test typing during a held initial check,
blocked submission, draft preservation and a real completed proof. This option
clears progress in the dedicated test profile.

Check one reference proof, empty goals and an invalid proof in **every bundled game**:

```sh
python3 web/tests/catalog-cases.py result-web > build/web-catalog-cases.json
node web/tests/browser-catalog.mjs http://localhost:8000/ build/web-catalog-cases.json
```

Use `--game=hhu-adam/robo` for a targeted Mathlib check after a runtime change;
the catalog/cover checks still cover all bundled games.

Generate every level of a course with `catalog-cases.py --all-levels-game OWNER/REPO`
(repeat the option for multiple courses). The browser harness then checks every
generated reference, plus empty/invalid proofs at each world's first checked level.
For a smaller boundary sample, add `--world-ends` to the harness: it retains the
first and last generated level of each world. Catalog membership, grouping and
the desktop two-column layout are checked even with a game filter. Different
import headers restart Lean, so a full replay can take substantially longer than
native validation with `tools/replay_catalog.py`.

`tools/check_package_parity.py APK WEB_DIRECTORY` compares the actual APK/web
catalogs and byte-compares their game JSON, translations and Lean sources.
Optional repeated `--game OWNER/REPO` arguments restrict those file comparisons;
catalog order, groups, revisions, options, libraries and credits always cover all games.

For a repeatable memory measurement, use a dedicated Chromium instance and close
other tabs in that instance. The benchmark creates and closes its own proof tab:

```sh
chromium --remote-debugging-port=9222 --user-data-dir=/tmp/lean-memory-test about:blank
node web/tests/browser-memory.mjs http://localhost:8000/ build/web-memory.json
# Also check that restarting the engine releases its previous heaps:
node web/tests/browser-memory.mjs http://localhost:8000/ build/web-restarts.json --restarts=3
# First-use timing: deletes only the library disk cache in this test origin.
node web/tests/browser-memory.mjs http://localhost:8000/ build/web-cold.json --cold-cache
```

The report includes elapsed proof-check startup time for each restart, worker
heap/filesystem sizes and thread counts. On Linux it
also reads renderer RSS/PSS from `/proc`, before and after page garbage collection;
compare `largestRendererRssBeforeGc` and `largestRendererRss` using the
same Chromium build and settings. Set `LEAN_BROWSER_DEBUG_URL` to use a different
DevTools port. Browser tests require Node with a built-in `WebSocket` (Node 22+).

Release checks must use the real packaged engine in a desktop browser: load a
world, inspect its empty goals/hints, submit a wrong proof, complete a level, move
to another level, change language, reload, and export/import progress
(`BUNDLE_URL=http://localhost:8000/ node web/tests/browser-progress.mjs` covers the
dialogs, with Playwright, and `web/tests/browser-navigation.mjs` the way from a level to
the console and back, Back, and the place in the list of games). Exercise
the console's `#eval`, `#check`, definitions across commands, Undo, Stop, saved
session Continue and file export. Test again from a nested URL on a plain static
server with no configured isolation headers, and with external requests blocked.
Compare proof results against `tools/check_level.py` / `tools/run_gates.py`; the
small transport tests do not establish proof-checking parity for all 1,354 levels.
