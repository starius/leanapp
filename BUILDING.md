# Building the APK

The APK is assembled from three inputs, each built by a script in this repository:

| Input | Built by | From |
|---|---|---|
| engine: `lean` and its libraries for Android arm64 | `engine/build-lean-android.sh` | Lean, libuv, OpenSSL, CaDiCaL, GMP |
| web client | `client/build-client.sh` | lean4game, with `client/*.patch` |
| content: games and libraries | `content/build_game.py` | the games pinned in `content/games.json` and their Lake packages |

`scripts/build-apk.sh` then builds the APK from these three inputs and `android/`.

The scripts fetch each source at its pinned revision from its upstream repository. A
release's source archive, `lean-offline-VERSION-source.tar.xz`, contains:
- all of these sources at the revisions that were built (its `SOURCES.md` lists them);
- this repository in `app/`.

Below, `$A` is the unpacked archive.

Requirements:
- Linux x86_64 with git, curl, python3, zstd, cmake, ninja, make and perl;
- Android SDK with platform 36 and build-tools, and NDK r29 (29.0.14206865);
- JDK 17, and Gradle 8.14.3 (only to create the Gradle wrapper);
- elan with the Lean toolchain v4.36.0;
- Node.js 20 or newer.

## 1. Engine

    ANDROID_NDK_HOME=/path/to/ndk BUILD_DIR=build/engine engine/build-lean-android.sh

The script:
1. clones Lean v4.36.0, libuv v1.51.0 and OpenSSL 3.5.4, plus CaDiCaL at the tag named in
   Lean's `CMakeLists.txt`;
2. downloads GMP 6.3.0;
3. patches Lean with `engine/patch-lean-sources.py`;
4. cross-compiles everything to `build/engine/out`.

To build from the archive's sources instead, put them where the script would clone them:

    mkdir -p build/engine/cadical/src
    cp -r $A/engine/lean4 $A/engine/libuv $A/engine/openssl build/engine/
    cp -r $A/engine/cadical build/engine/cadical/src/cadical
    tar xJf $A/engine/gmp-6.3.0.tar.xz -C build/engine
    LEAN_SRC_HASH=<the revision of engine/lean4 in SOURCES.md> \
      ANDROID_NDK_HOME=/path/to/ndk BUILD_DIR=build/engine engine/build-lean-android.sh

### Relinking with a modified GMP

GMP is built from `build/engine/gmp-6.3.0` into `build/engine/gmp-install` and linked
statically into `libleanshared.so`. To use a modified GMP:

    rm -rf build/engine/gmp-6.3.0 build/engine/gmp-install
    cp -r /path/to/modified-gmp build/engine/gmp-6.3.0
    FORCE_CONFIGURE=1 ANDROID_NDK_HOME=/path/to/ndk BUILD_DIR=build/engine engine/build-lean-android.sh

For another GMP version, set `GMP_VERSION` and use `build/engine/gmp-$GMP_VERSION`. Then build
the APK (step 4) with the new engine and the same client and content.

## 2. Client

    client/build-client.sh $A/client/lean4game    # or a new directory: it clones lean4game

This applies `client/world-layout-dagre.patch` to lean4game at the pinned revision, then runs
`npm ci` and `npm run build:client`. The client is written to `client/dist` in that
directory. `$A/client/npm` has the registry tarballs of the npm packages that can be bundled
into it, matching `package-lock.json` as patched.

## 3. Content

    content/build_game.py --src build/src --out build/content

For every game of `content/games.json`, this:
1. clones the game at its pinned commit into `build/src`;
2. fetches Mathlib's prebuilt files where the game uses Mathlib (`lake exe cache get`);
3. builds it with the package versions in its `lake-manifest.json`;
4. packs it with `content/pack_game.py`.

The archive's `games/` and `lake/` hold the same sources.

## 4. APK

    ENGINE_OUT=build/engine/out CLIENT_DIST=$A/client/lean4game/client/dist \
    CONTENT_OUT=build/content SIGNING=my-signing.properties VERSION_NAME=0.4.0 VERSION_CODE=7 \
    ANDROID_HOME=/path/to/sdk ANDROID_NDK_HOME=/path/to/ndk GRADLE=/path/to/gradle \
      scripts/build-apk.sh

`my-signing.properties` names your own key: `storeFile`, `storePassword`, `keyAlias` and
`keyPassword`. The APK is written to `build/dist`.

To install it in place of the published app, uninstall that app first ([LICENSES.md](LICENSES.md)).
