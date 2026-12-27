# Building the APK

The APK is assembled from six parts, each built from pinned sources:

| Part | Built by | From |
|---|---|---|
| engine: `lean` and its libraries for Android arm64 | `engine/build-lean-android.sh` | Lean, libuv, OpenSSL, CaDiCaL, mimalloc, GMP |
| web client | `client/build-client.sh` | lean4game, with `client/*.patch` |
| the Lean console's page | `console/build-console.sh` | `console/`, with @leanprover/unicode-input from the client's npm packages |
| content: games and libraries | `content/build_game.py`, `content/pack_game.py`, `content/finalize_content.py` | the games pinned in `content/games.json` and their Lake packages; the app's translations of them (`content/i18n`) |
| offline Mathlib documentation | `docgen/build_docs.py` | doc-gen4 (the tag of the Lean version) with its Lake packages, MathJax's npm package, Mathlib's build and the games' links |
| the About page's credits and the license texts | `credits/make_credits.py` | the sources of the other parts, `credits/components.json`, the games' credits in `content/games.json` |

`scripts/apk-inputs.sh` puts them where the Gradle build in `android/` reads them, and
`scripts/check-apk.sh` checks the APK. The version is in `android/version.properties`.

## With Nix

The standalone desktop browser targets are described in [web/README.md](web/README.md#with-nix):
`nix build .#web` builds the full catalog and `nix build .#web-nng4` builds a smaller
Natural Number Game bundle. The iPhone app, whose last step runs on a Mac, is described in
[ios/README.md](ios/README.md). The default target below remains the Android APK.
The local server started by `nix run .#web-nng4` disables HTTP caching so rebuilt
files are refreshed even though Nix gives outputs fixed timestamps.

On Linux (x86_64 or aarch64) with Nix, flakes enabled:

    nix build .

builds the unsigned APK, `result/lean-offline-VERSION-unsigned.apk`. Sign it with your key,
outside the Nix store:

    nix run .#sign -- lean-offline-VERSION.apk --ks my-release.jks --ks-key-alias release

The options after the file name are `apksigner sign`'s; without `--ks-pass` it asks for the
password. It checks the APK's alignment, signs a copy and verifies it. The signed APK is the
unsigned one plus an APK Signature Scheme v3 block and nothing else: no v1 (JAR) signature, the
archive's alignment kept (`--alignment-preserved`), no v4 signature file; it checks that with
apksigcopier. To install the result in place of the published app, uninstall that app first
([LICENSES.md](LICENSES.md)).

### Checking a published APK

The build is reproducible: the same source gives the same unsigned APK, byte for byte, on any
x86_64 or aarch64 Linux machine. A signature cannot be reproduced without the key, so a
published APK is checked the way F-Droid checks reproducible builds signed by their developers:
copy its signature onto your own build and see whether the result verifies. In a checkout of
the release's tag (or the release's source archive):

    nix run .#verify -- lean-offline-VERSION.apk

builds the unsigned APK (if it is not built yet), prints both SHA-256s and the APK's signing
certificate, and says MATCH (exit status 0) if the published APK is exactly this build plus its
signature. That it is the developer's APK is a separate check: the certificate's SHA-256 must be
the one in [README.md](README.md#building). APKs signed before v0.6.1 have a v1 signature and a
layout that the signing tool changed; for them it compares the files inside instead (CONTENTS
MATCH, exit status 3). An APK whose signature does not verify, or that differs, gets exit
status 1.

Building accepts the license of the Android SDK (the flake sets
`android_sdk.accept_license`).

### What it builds

Every part is a package of the flake (`nix build .#NAME`):

| Package | |
|---|---|
| `engine` | `engine/build-lean-android.sh` with the pinned sources in place (no network) |
| `client` | lean4game with `client/*.patch`, its npm packages fetched by hash |
| `console` | the Lean console's page, bundled with the client's npm packages |
| `mathlibCache` | Mathlib's prebuilt files, as `lake exe cache get` downloads them |
| `game-REPO` | one game, built with `lake build` offline and packed by `pack_game.py` |
| `contentMerged` | the games' trees merged, in the order of `content/games.json` |
| `content` | the merged games with the app's translations (`content/finalize_content.py`) |
| `docs` | doc-gen4 built offline, then `docgen/build_docs.py` with Mathlib's prebuilt files |
| `credits` | `credits/make_credits.py` with the pinned sources and the client's npm packages |
| `apk` (default) | the unsigned APK: `apk-inputs.sh`, Gradle offline, `check-apk.sh` |
| `web`, `web-nng4`, `web-with-docs` | standalone browser files: full catalog, NNG sample, or full catalog with documentation |
| `web-engine`, `web-client`, `web-credits` | the browser's wasm64 engine, desktop client, and license notices |
| `web-tests` | browser runtime and packaging unit tests, including read-only Nix inputs |
| `catalog-tests` | every game appears once in its group and matches its generated source pin |
| `lean`, `ndk`, `aapt2`, `androidSdk` | the tools |

The games are built one after another: a game's `lake build` uses every core and a lot of
memory. `nix flake check` runs `toolchain-test`, which exercises the Android tools,
`web-tests` for the browser runtime and packaging, and `catalog-tests` for the shared catalog.

Google ships the NDK's compiler toolchain and `aapt2` only for x86_64 Linux. On an aarch64
host the flake runs these same programs under QEMU user-mode emulation (`nix/x86-64.nix`,
`nix/ndk.nix`). Both kinds of host build the same APK, byte for byte; on aarch64 the engine
takes longer.

A build needs about 50 GB of disk (Nix store and build directories) and 16 GB of memory. On
16 cores it takes about 1¼ hours on x86_64 and 1½ hours on aarch64, where the engine alone
takes an hour.

### Pinned inputs

- `flake.lock`: nixpkgs.
- `nix/web-sources.json`: the browser-specific libuv source (its Emscripten and LLVM
  toolchain comes from the nixpkgs pin).
- `nix/sources.json`: every source with its hash: Lean (source, and the release toolchains
  that build the games), libuv, OpenSSL, CaDiCaL, mimalloc, GMP, lean4game, each game and
  each Lake package of their manifests, doc-gen4 with the packages of its manifest, and MathJax.
  `nix/update-sources.py` regenerates it from `content/games.json` and the games' and
  doc-gen4's `lake-manifest.json`. Game manifests are read after their compatibility
  patches, so the pins match the versions actually built. `--games-only` refreshes
  game inputs while retaining engine, toolchain and documentation pins.
- `content/games.json` is shared by APK and web, including groups, credits and translations.
  `cover_image` selects app-owned artwork from `content/covers`; the finalize step copies
  it and updates tile metadata before either platform packs its content.
  `source_dir` selects a nested Lake workspace (default `.`); root notices remain included.
  `validation_targets` builds extra correctness models, such as QIGame's `Model`, before
  packing. Only the `Game` import closure is distributed, so a validation-only model does
  not enlarge the runtime libraries. Both the Nix and manual builders honor these fields.
  `package_patches` maps a pinned Lake package name to patches in
  `content/patches/REPO`, applied after dependency checkout and before Lake loads it.
  Three-Valued Semantics uses this for its original linglib dependency; its port
  preserves the imported course API on Lean 4.36.
  `local_source` selects an authored course under `courses/`. For these entries,
  `commit` is a SHA-256 identity of the authored files, not a remote Git revision.
  `nix/update-sources.py --local-games-only` refreshes these course identities and
  file lists while requiring remote-game pins to remain unchanged. Nix verifies
  the identity before building, and the manual builder copies the same files.
  Generated Lake/template outputs are excluded; `.i18n/config.json` is retained.
- `nix/hashes.json`: hashes known only from a build: the Mathlib cache and the client's npm
  packages. To update one, set it to `""` and build: Nix reports the new hash.
- `nix/gradle-deps.json`: the Gradle and Maven artifacts (nixpkgs' Gradle support). To update
  it: `nix build .#apk.mitmCache.updateScript -o fetch-deps && ./fetch-deps`.

### Relinking with a modified GMP

GMP is linked statically into `libleanshared.so`. To build the APK with a modified GMP (a
directory, or a tarball that unpacks to `gmp-6.3.0`):

    nix build --impure --expr '
      let p = (builtins.getFlake (toString ./.)).packages.${builtins.currentSystem}; in
      p.apk.override (a: { inputs = a.inputs // {
        engine = p.engine.override { gmpSrc = /path/to/modified-gmp; }; }; })'

## Without Nix

The scripts fetch each source at its pinned revision from its upstream repository. A
release's source archive, `lean-offline-VERSION-source.tar.xz`, contains:
- all of these sources at the revisions that were built (its `SOURCES.md` lists them);
- this repository in `app/`.

Below, `$A` is the unpacked archive.

Requirements:
- Linux x86_64 with git, curl, python3 with NumPy, zstd, cmake, ninja, make, m4 and perl;
- Android SDK with platform 36 and build-tools 35.0.0, and NDK r29 (29.0.14206865);
- JDK 17, and Gradle 8.14.3 (only to create the Gradle wrapper);
- elan with the Lean toolchain v4.36.0;
- Node.js 20 or newer.

### 1. Engine

    ANDROID_NDK_HOME=/path/to/ndk BUILD_DIR=build/engine engine/build-lean-android.sh

The script:
1. clones Lean v4.36.0, libuv v1.51.0 and OpenSSL 3.5.4, plus CaDiCaL and mimalloc at the
   tags named in Lean's `CMakeLists.txt`;
2. downloads GMP 6.3.0;
3. patches Lean with `engine/patch-lean-sources.py`;
4. cross-compiles everything to `build/engine/out`.

To build from the archive's sources instead, put them where the script would clone them:

    mkdir -p build/engine/cadical/src
    cp -r $A/engine/lean4 $A/engine/libuv $A/engine/openssl $A/engine/mimalloc build/engine/
    cp -r $A/engine/cadical build/engine/cadical/src/cadical
    tar xJf $A/engine/gmp-6.3.0.tar.xz -C build/engine
    mkdir -p build/engine/lean4/.git/objects build/engine/lean4/.git/refs
    echo <revision> > build/engine/lean4/.git/HEAD
    LEAN_SRC_HASH=<revision> ANDROID_NDK_HOME=/path/to/ndk BUILD_DIR=build/engine \
      engine/build-lean-android.sh

`<revision>` is the revision of `engine/lean4` in `SOURCES.md`; Lean's build embeds the
revision it reads from `.git/HEAD`.

To relink with a modified GMP: GMP is built from `build/engine/gmp-6.3.0` into
`build/engine/gmp-install`.

    rm -rf build/engine/gmp-6.3.0 build/engine/gmp-install
    cp -r /path/to/modified-gmp build/engine/gmp-6.3.0
    FORCE_CONFIGURE=1 ANDROID_NDK_HOME=/path/to/ndk BUILD_DIR=build/engine engine/build-lean-android.sh

For another GMP version, set `GMP_VERSION` and use `build/engine/gmp-$GMP_VERSION`.

### 2. Client

    client/build-client.sh $A/client/lean4game    # or a new directory: it clones lean4game

This applies the patches in `client/` to lean4game at the pinned revision, then runs
`npm ci` and `npm run build:client`. The client is written to `client/dist` in that
directory. `$A/client/npm` has the registry tarballs of the npm packages that can be bundled
into it, matching `package-lock.json` as patched.

The Lean console's page is bundled with esbuild and @leanprover/unicode-input from the same
`node_modules`:

    console/build-console.sh $A/client/lean4game build/console

### 3. Content

    content/build_game.py --src build/src --out build/content

For every game of `content/games.json`, this:
1. clones a remote game at its pinned commit into `build/src`, or copies and
   verifies an authored course against its local source digest;
2. fetches Mathlib's prebuilt files where the game uses Mathlib (`lake exe cache get`);
3. builds its Lake workspace with the versions in its `lake-manifest.json`, including any
   `validation_targets`;
4. packs it with `content/pack_game.py`.

Then `content/finalize_content.py` applies the app's translations of the games and its changes
to their texts (`content/i18n`, see its README). The archive's `games/` and `lake/` hold the
same sources.

### 4. Offline documentation

    CLIENT_SRC=$A/client/lean4game docgen/build-docs.sh

This clones doc-gen4 at the revision pinned in `nix/sources.json` into `build/docgen`
(the archive's `docgen/doc-gen4` and `lake/` hold it and its packages), applies
`docgen/doc-gen4-init.patch` and builds it; downloads MathJax's npm package (also in the
archive's `docgen/`) and checks its hash; then documents the modules of what the games in
`build/content` link to, with the Mathlib of a game built in `build/src`, into `build/docs`.

### 5. Credits and license texts

    credits/make_credits.py --sources $A --content build/content \
      --ndk-notice /path/to/ndk/toolchains/llvm/prebuilt/linux-x86_64/NOTICE --out build/credits

This writes the About page's list of the app's parts (`credits.json`) and the notices file
(`notices.txt`: [LICENSES.md](LICENSES.md) and the license texts of every part) from the
archive's sources and npm packages, `credits/components.json` and `content/games.json`. It
fails if a part with a license text has no entry in the list, or the other way round.

### 6. APK

    ENGINE_OUT=build/engine/out CLIENT_DIST=$A/client/lean4game/client/dist \
    CONSOLE_DIST=build/console CONTENT_OUT=build/content DOCS_OUT=build/docs CREDITS_OUT=build/credits \
    SIGNING=my-signing.properties \
    ANDROID_HOME=/path/to/sdk ANDROID_NDK_HOME=/path/to/ndk GRADLE=/path/to/gradle \
      scripts/build-apk.sh

`my-signing.properties` names your own key: `storeFile`, `storePassword`, `keyAlias` and
`keyPassword`; without it the APK is unsigned. The APK is written to `build/dist`.
