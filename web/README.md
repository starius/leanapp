# Standalone desktop browser build

This is a browser-only port. A static HTTP server serves files; Lean runs in a Web
Worker on the user's computer. There is no Lean process, Node API, Android bridge,
CDN or remote proof-checking service at runtime.

This port is experimental. The prepared sample bundle at `build/standalone` contains
the Natural Number Game; the build accepts the complete existing game catalog too.

## Verification status

Tested with desktop Chromium 159 on a plain static server at a nested URL:

- Desktop catalog, cover images, game page, hash navigation and shared-memory isolation.
- Real Lean 4.36: initial goals, rejection of a wrong proof, and completed proofs in
  NNG Tutorial levels 1 and 2, using `Game.checkProof` and the same packed libraries
  as Android. Native Lean also completes Tutorial/1 with these libraries.
- Submitting `rfl` through the desktop interface completes the level and saves progress.
- Real console evaluation, definitions across commands, Undo, Stop, reload without
  replay and explicit Continue.
- Unit tests cover UTF-8 transport, thread rings, API paths, result normalization,
  packing, engine/library compatibility and saved-console replay.

The sample is about 431 MiB. Its first check loads roughly 1 GiB of libraries and
uses several GB of RAM. The generated JavaScript loader uses compact exports and
cached symbol indices to avoid repeatedly scanning the engine's large export table.
Full parity across all 879 levels and other browsers has not been verified.

## Build

### With Nix

On x86_64 or aarch64 Linux, build the smaller Natural Number Game bundle:

```sh
nix build .#web-nng4 -o result-web
nix run .#web-nng4 -- --port 8000
# Open http://localhost:8000/
```

`nix build .#web -o result-web` includes the full game catalog. `web-with-docs`
also includes the offline documentation. The `web` and `web-nng4` apps only run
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

Use Linux, Python 3, Node 20+, the native Lean **v4.36.0** release toolchain, and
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
module service workers and gzip DecompressionStream support. Chromium is the initial
validation target. Opening `index.html` as a `file://` URL does not work: browsers
restrict workers and service workers there. No internet connection is needed when
serving the complete directory from localhost.

Progress and console history are stored in the browser's storage for that origin.
Keep the same hostname and port to keep using that progress, or export it before
switching origins. Clearing site data deletes it. Saved console commands require
Continue before running again, because commands can execute code.

## Static hosting later

Navigation uses hashes (`index.html#/g/...`), and local assets use relative URLs.
The service worker adds the isolation headers required for shared memory, including
on static hosts that cannot set response headers. The first visit reloads once.
A `.nojekyll` file is included for GitHub Pages. No deployment is configured or run.
The current `lean.wasm` is about 131 MiB. Check per-file and total-site limits and
adapt the engine packaging before a Pages release.

## Validation

```sh
node --test web/tests/*.test.mjs
python3 -m unittest discover -s web/tests -p '*_test.py'
```

To reproduce the C++/JavaScript transport check without building Lean, run
`web/tests/build-transport.sh build/web-transport`, then serve that directory with
`web/serve.py`. This test exercises pthread startup and Unicode bytes; it does not
check a proof.

With Chromium running with `--remote-debugging-port=9222`, run
`node web/tests/browser-smoke.mjs http://localhost:8000/` to check actual NNG
proofs through the browser API, or add `--ui-only` to check the catalog and game page alone. `--ui-proof` also
submits a tactic through the desktop interface and checks saved progress.
`node web/tests/browser-console.mjs http://localhost:8000/` exercises the real console.

Release checks must use the real packaged engine in a desktop browser: load a
world, inspect its empty goals/hints, submit a wrong proof, complete a level, move
to another level, change language, reload, and export/import progress. Exercise
the console's `#eval`, `#check`, definitions across commands, Undo, Stop, saved
session Continue and file export. Test again from a nested URL on a plain static
server with no configured isolation headers, and with external requests blocked.
Compare proof results against `tools/check_level.py` / `tools/run_gates.py`; the
small transport tests do not establish proof-checking parity for all 879 levels.
