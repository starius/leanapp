# Licenses

This repository, the app's own code, is under the MIT License ([LICENSE](LICENSE)). The APK
also contains the parts below, each under its own license. The app's About page lists them with
their authors and links (`assets/credits.json`, from `credits/components.json`,
`content/games.json` and the client's npm packages), and opens the notices file
(`assets/notices.txt`, `credits/make_credits.py`).

Each release is published with two companion files:
- `lean-offline-VERSION-source.tar.xz`, the source of every part at the revision that was
  built, with its license files (listed in its `SOURCES.md`), except the prebuilt Android
  libraries (AndroidX, the Kotlin standard library, XZ for Java) and the NDK's C++ runtime;
- `lean-offline-VERSION-notices.txt`, this file followed by the license texts of every part:
  the APK's `assets/notices.txt`.

[BUILDING.md](BUILDING.md) describes how to rebuild the APK from them.

| Part | In the APK | License |
|---|---|---|
| This app | `classes.dex`, `assets/web/bridge.js` | MIT |
| lean4game client | `assets/client` | GPL-3.0 |
| npm packages bundled into the client | `assets/client` | their own, mostly MIT (in the source archive under `client/npm`) |
| The Lean console's page | `assets/console` | MIT |
| App-owned generated game covers (`content/covers`, prompts and provenance in its README) | game bundles | MIT |
| @leanprover/unicode-input (vscode-lean4's Unicode abbreviations and their table), bundled into the console's page | `assets/console/console.js` | Apache-2.0 (`assets/console/LICENSE-unicode-input.txt`) |
| Robo's illustrations by Dušan Pavlić ([hhu-adam/Robo-Images](https://github.com/hhu-adam/Robo-Images)), in the lean4game client, in Robo and as the cover of QIGame | `assets/client` (`RoboSurprised.png`, `logo192.png`, `logo512.png`), the game bundles of Robo and QIGame | CC BY 4.0 |
| Fonts of the lean4game client: JuliaMono, Noto Color Emoji (subset) | `assets/client`; JuliaMono in `assets/docs/fonts` (the client loads that copy) | SIL Open Font License 1.1 |
| Font of the lean4game client: Roboto Slab | `assets/client` | Apache-2.0 |
| Offline Mathlib documentation: doc-gen4's scripts and styles, and the pages it generated from the declarations and docstrings of Lean, Mathlib, Batteries and their dependencies | `assets/docs` | Apache-2.0 |
| MathJax | `assets/docs/mathjax` | Apache-2.0 |
| GameServer (lean4game's Lean package) | compiled into every game's bundles | GPL-3.0 |
| Set Theory Game (STG4) | its game bundle | GPL-3.0 |
| Natural Number Game, Robo; Mathlib, Batteries, Aesop, Qq, ProofWidgets, Plausible, LeanSearchClient, importGraph, i18n, CSLib | bundles | Apache-2.0 |
| Quantum Computing Game, QIGame, Exploring Physlib; Physlib and linglib | game and library bundles | Apache-2.0 |
| Abstract Algebra Game, Three-Valued Semantics, Microeconomics Game | game bundles | MIT |
| Authored Game Theory and Bitcoin Consensus courses | game bundles | Original course code/text under MIT; selected reused protocol/mathematical modules under Apache-2.0, with upstream notices and MIT fixture notices retained |
| A Lean Intro to Logic, Reintroduction to Proofs, Knights and Knaves, Linear Algebra Game, Number Theory Game, Introduction to Program Verification, Hilbert Geometry Game, Vector Calculus in Lean (the app shows its cover's chart only: `cover_crop` in `content/games.json`) | bundles | MIT |
| Translations of games made for this app (`content/i18n`, e.g. the Natural Number Game in Spanish, A Lean Intro to Logic in Russian) | the game's bundle | the license of the game they translate |
| Lean 4 (engine and core library) | `lib/arm64-v8a/liblean*.so`, `libInit_shared.so`, bundles | Apache-2.0 |
| libuv | `libleanshared.so` | MIT |
| OpenSSL | `libleanshared.so` | Apache-2.0 |
| CaDiCaL | `libleanshared.so` | MIT |
| mimalloc | `libleanshared.so` | MIT |
| GMP | `libleanshared.so`, linked statically | LGPL-3.0 (GMP is dual-licensed under LGPLv3 or GPLv2; used here under LGPLv3) |
| LLVM libc++ (Android NDK) | `libc++_shared.so` | Apache-2.0 with LLVM Exceptions |
| XZ for Java | `classes.dex` | 0BSD |
| AndroidX (webkit, core, annotation and annotation-experimental, lifecycle, versionedparcelable, collection, arch core), Kotlin standard library, JetBrains Java Annotations | `classes.dex` | Apache-2.0 |

## The GPL-3.0 parts and what the app changes

- **The lean4game client** is built from its source with the patches in `client/`
  (`client/build-client.sh`):
  - `world-layout-dagre.patch` has the world map laid out by dagre (MIT) instead of klay.
    Upstream lean4game uses klay, whose klayjs is under EPL-1.0, which is not compatible with
    GPL-3.0.
  - `goal-tabs-input.patch` disables the command input while another goal than the first is
    shown, as the official server's client does (a command applies to the first goal).
  - `console-link.patch` adds "Lean console" to the menu, which opens the app's Lean console
    (a screen of the app's own, not part of the client), and its name in the client's
    languages.
  - `display-intermediate-goals.patch` is lean4game's own later fix (commit d49ed9a3), which
    shows "Intermediate goal solved! 🎉" after a command that solves a goal.
  - `inventory-same-names.patch` shows items of the inventory that share their display name
    (e.g. Robo's `Set.subset_iff` and `Finset.subset_iff`, both "subset_iff") by their full
    names.
  - `inventory-category-translations.patch` displays inventory-category labels in the game's
    language, retaining the original category keys for filtering and selection.
  - `lean-errors.patch` shows the server's explanation of a failed request, starts a Lean
    instance that is gone again without showing an error, and adds a button to check again or
    to start Lean again.
  - `level-loading.patch` shows a level's introduction and its statement while Lean loads it,
    and says in the disabled input what Lean is doing.
  - `markdown-fence.patch` ends a code block at a closing fence followed by punctuation
    ("```."), which Robo's texts use.
  - `prepare-levels.patch` asks the app's server to load a level's imports before the level is
    opened: a world's first level on its introduction, and the next level of a world.
  - `tile-groups.patch` shows each group of the app's list of games (`group` in the app's
    `/api/games`) as a panel of its own colour under its numbered title, which stays at the top
    while the group's games scroll by, and the groups' texts in the client's languages.
  - `zz-app-texts.patch` replaces the texts about the website (its server, its capacity, its
    hosting, its contact) with texts about the app, adds an About page that lists the app and
    every part of it with its authors, a link and its license (from the app's `/api/credits`;
    the old `/impressum` address opens it), and shows on each game's page and in its Game Info
    who made the game, a link to the original and its translators. It is named to apply after
    the others, as it edits the client's translations.
  - `zz-mobile-only.patch` removes the settings page: the app shows the client's mobile layout
    (the one that works on a phone) in the light theme, with the locked inventory items, and
    languages by their codes (the flags, whose images were loaded from the web, and
    react-country-flag are gone). A game's cover is shown whole, in its own proportions, and
    its short description whole (it was cut to two lines).

  The app serves the client from the APK and loads
  `android/app/src/main/assets/web/bridge.js` into its page (`MainActivity.kt`), which
  connects it to the Lean server on the device instead of a remote one. The client, with the
  patches and `bridge.js`, is distributed under GPL-3.0.
- **GameServer** and **STG4** are compiled unmodified by Lake. As in every library package,
  `content/slim_oleans.lean` replaces the theorem proofs in the private part of their
  compiled modules (`.olean.private`) with `sorryAx`.
- **Game patches.** Two games (Robo, Reintroduction to Proofs) are built with
  `content/patches/REPO/tactic-priority.patch` (listed in `content/games.json`). The
  patch gives the game's own versions of tactics such as `rw` priority over the built-in
  tactics of the same syntax. Otherwise Lean v4.36 parses such a command both ways and can lose
  its error message (e.g. NNG's `rw [h]` with an unknown `h` showed no error).
- **Corresponding source.** The corresponding source of these parts is in the source archive:
  - their sources at the built revisions;
  - the npm packages bundled into the client;
  - this repository's scripts that build, change and package them (`content/`, `engine/`,
    `scripts/`, `android/`, `client/`, `credits/`).

  This repository's MIT license is compatible with GPL-3.0.

## The offline documentation

The pages in `assets/docs` are doc-gen4's output for the modules the games link to
(`docgen/build_docs.py`), with these changes: MathJax and JuliaMono are loaded from the APK
instead of from the network, a polyfill script is dropped, and the Lato font falls back to
the system's. doc-gen4 is built with `docgen/doc-gen4-init.patch` (it documents a module of
Lean's core with all of `Init` loaded). The source archive has doc-gen4 and the Lake packages
it is built with (leansqlite with SQLite, UnicodeBasic, BibtexQuery, MD4Lean with md4c, Cli;
Apache-2.0, MIT and SQLite's public domain dedication), and MathJax's npm package.

## GMP (LGPL-3.0)

GMP 6.3.0 is linked statically into the engine library `libleanshared.so`, together with Lean,
libuv, OpenSSL, CaDiCaL and mimalloc. You may:
- modify the engine for your own use;
- relink it with a modified GMP;
- reverse engineer it to debug such modifications.

The source archive contains GMP's release tarball and the complete source of the rest of the
engine, with the scripts and patches that build it. [BUILDING.md](BUILDING.md) describes how to
rebuild the engine with another GMP and install the result.

## Installing a modified version

Android installs an APK signed with any key. A version signed with a different key cannot
update the installed app: uninstall it first. Uninstalling deletes the app's data, so before
that download each game's progress from the game's menu, and upload it again afterwards.

## What the reduced libraries mean for checking

To save space, the library modules installed on the device keep every declaration but not the
proofs of library theorems. A proof checked in the app relies on those theorems as stated: the
app checks your proof as the game server does, but it cannot be used to audit the libraries.
