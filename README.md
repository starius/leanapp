# Lean Offline

Lean 4 games on Android, with every proof checked by Lean on the phone. No internet
connection is needed: the APK contains Lean v4.36, the games and the libraries they use,
Mathlib included.

The app runs the interface of the games' website, the
[lean4game](https://github.com/leanprover-community/lean4game) client. Lean checks your
proof as the game server does: goals, errors, hints and completed levels.

Version 0.13.1. The app has a Lean reading course, games and a Lean console.
Offline books and importing Lean projects are planned
([IMPLEMENTATION.md](IMPLEMENTATION.md#milestones)).

## Read Lean before the games

The reading course, "Tutorial" in the app, appears above the game groups. It
has five worlds. "Lean basics" is the original course of 44 lessons. "Read a
specification", "Systems that change and fail" and "Audit a contract" add 61
lessons and lead to the contract of a small message outbox, which learners
read on their own. "First proofs" has four optional lessons. All 252 exercises
have three progressive hints and feedback. The 111-entry Inventory, personal
notes and review queue follow the reading style of AnTT Reader. No earlier
Lean game is required, and notebooks from earlier versions keep their place.
The course's progress is exported and imported together with the games'.

The course teaches how to read definitions, types, binders, assumptions and
conclusions, then laws inside records, claims about lists, possible histories,
calls that can fail, machine numbers and what a proof leaves open. It grades
bundled reading answers and fragments. Arbitrary proof submissions are checked
in the games and console. Android and desktop receive the same reader assets.
See [the reader guide](reading/README.md) and the reviews of its
[first](research/lean-reading-course-2026-12-24.md) and
[later worlds](research/lean-reading-worlds-2026-12-25.md).

## Games

Twenty-two games, 1,772 levels. The app lists them in three groups, easiest first
([why](IMPLEMENTATION.md#the-order-of-the-games-v044)):

| Group | Game | Levels | Translated by the game |
|---|---|---|---|
| Start here | [Natural Number Game](https://github.com/leanprover-community/NNG4) | 79 | de, en, fr, it, ko, pt-BR, ru, uk, zh |
|  | [A Lean Intro to Logic](https://github.com/Trequetrum/lean4game-logic) | 88 | en |
|  | [Set Theory Game](https://github.com/djvelleman/STG4) | 51 | en, es, ru |
|  | [Knights and Knaves](https://github.com/JadAbouHawili/KnightsAndKnaves-Lean4Game) | 59 | en |
| Proofs and foundations of mathematics | [Number Theory Game](https://github.com/k88-b/NumberTheoryGame) | 64 | en, ru |
|  | [Hilbert Geometry Game](https://github.com/mmasdeu/geometry) | 36 | en |
|  | [Reintroduction to Proofs](https://github.com/emilyriehl/ReintroductionToProofs) | 158 | en, ru |
|  | [Reintroduction to Proofs, Verbose Lean edition](https://github.com/emilyriehl/VerboseReintroductionToProofs) | 158 | en |
| University courses | [Robo](https://github.com/hhu-adam/Robo) | 157 | de, en, es, ru, zh |
|  | [Three-Valued Semantics](https://github.com/linglib-community/heim-kratzer-lean4) | 24 | en |
|  | [Linear Algebra Game](https://github.com/ZRTMRH/LinearAlgebraGame) | 43 | en |
|  | [The Abstract Algebra Game](https://github.com/PeterQJD/AbstractAlgebraGame) | 46 | en |
|  | [Microeconomics Game](https://github.com/artdol/MicroeconomicsGame) | 20 | en |
|  | [Probability Game, offline proof edition](https://github.com/pfaffelh/probability-game) | 121 | en, de |
|  | [Game Theory](courses/game-theory.md) | 83 | en |
|  | [Introduction to Program Verification](https://github.com/GitHubAvailable/ProgramVerificationGame) | 48 | en, zh |
|  | [Bitcoin Consensus](courses/bitcoin-consensus.md) | 82 | en |
|  | [Real Analysis, The Game](https://github.com/AlexKontorovich/RealAnalysisGame) | 139 | en |
|  | [Vector Calculus in Lean](https://github.com/andrewpringle/LEAN-Server-Vector-Calculus-Game) | 96 | en |
|  | [Exploring Physlib](https://github.com/tachyonicbytes/lean4physics-game) | 33 | en |
|  | [The Quantum Computing Game](https://github.com/tachyonicbytes/lean4quantum-game) | 74 | en |
|  | [Quantum Game](https://github.com/etjoa002/QIGame) | 113 | en |

Every game is in ten languages: de, en, es, fr, it, ko, pt-BR, ru, uk and zh. Where a game
had no translation into a language, or only part of one, the app adds its own. The original
eleven games use translations by Claude and Codex, reviewed by Boris Nagaev. The algebra
and two quantum courses are translated by Claude in context, with technical review of every
catalog by Astra 6.3 Ultra; native-speaker review is pending. A game's Info page names its translators and reviewers.
Physics, Three-Valued Semantics and Microeconomics use context-based translations by
Astra 6.3, with Lean identifier and markup checks and technical review with Codex.
Native-speaker review of these translations is still pending.
The authored Game Theory and Bitcoin Consensus courses use contextual translations
by Codex and Astra 6.3, with technical review; native-speaker review remains pending.
The Probability and Real Analysis courses are translated by Claude in context; the
Russian and Ukrainian Real Analysis catalogs also keep earlier passages by Codex and
Astra 6.3. The Verbose Lean edition combines upstream translations with texts that
Claude reviewed and corrected. Code, placeholders and markup are checked. Native-speaker
review remains pending. The reader is also available in all ten languages.
The app's own texts are in the same ten languages.

This is a curated catalog. More current-engine courses, older ports and translation variants
are recorded in [the discovery inventory](research/lean-game-integration-2026-12-20-v2.md).
Among the original eleven games, seven use the lean4game maintainers' ports to Lean v4.36;
five ports were still open pull requests when pinned. `content/games.json` pins each game
and assigns its group once for both Android and web.

The 0.8.0 [integration review](research/physics-semantics-microeconomics-2026-12-20.md)
records the three course ports, contextual translations, browser-compatible induction proof,
resource observations and validation limits.

The [authored courses](courses/README.md) teach subject knowledge through concrete
examples, not the APIs of their supporting libraries. Game Theory runs from payoff
tables to strategic interaction and two determinacy bridge worlds. Bitcoin follows
bytes through selected mainnet rules using Core v28.0 as a reference. It does not
claim exhaustive consensus coverage or equivalence with a Bitcoin Core node.
The [0.9.0 implementation report](research/game-theory-bitcoin-implementation-2026-12-20.md)
records the course coverage, proof checks, translations and release artifacts.

The teaching revision introduces each new concept and notation before its
exercise, with worked payoff and byte tables and brief Lean reminders. Each
authored proof checkpoint has conceptual guidance and two optional, increasingly
specific hints. These hints follow intermediate goals and student-chosen names.
The [teaching review](research/course-teaching-review-2026-12-20.md) records the
checks and remaining review limits.
The [0.9.1 release record](research/course-teaching-release-2026-12-20.md)
includes the signed packages, browser checks and substantial remaining RAM use.

## Lean console

"Lean console" in the menu: Lean commands one after another, as in a REPL. What one command
defines, the next can use, and each gets Lean's answer: the output of `#eval`, `#check` and
`#print`, warnings, errors with their goals.

- Imports: Lean alone, common parts of Mathlib (its main tactics, the real numbers, finite
  sums), or other modules of the games' libraries. The app has the parts of Mathlib that its
  games use, not all of Mathlib, so neither `import Mathlib` nor `import Mathlib.Tactic` works.
  The first import unpacks the libraries no game opened so far has (up to 1.3 GB).
- Examples for learners, shown in a new session and in the menu: computing, asking what
  something is, definitions, proofs with tactics, with the goal shown as in the games, and
  hypotheses as in the games (`variable`). Tap one to put it into the input. A command that is
  not a command, such as `x : B` or a tactic on its own, gets a hint on what to write instead.
- Edit (the last command goes back into the input, to change it and run it again), Undo (the
  last command), New session, Stop (a command that takes too long; it goes back into
  the input), history, Lean's Unicode abbreviations (`\to` becomes `→`), and export as a
  `.lean` file. Tap a command or an answer to copy it.
- From a lesson of the Tutorial and from a level of a game: "Run in the console" on a piece of
  code, and "Console" above a level, open it there with the imports and the code it needs. A
  level brings your proof so far. "Back to the lesson" or "Back to the level" returns with one
  tap to where you were.
- Each time the console opens it starts with an empty session, or with the code of the lesson or
  level. "Past sessions" in its menu has the 200 most recent ones with their times. Open one to
  go on with it: its commands show their saved answers, and Lean checks them again only when you
  tap Continue, as a command can run code. The sessions are part of the exported progress.

## Using the app

- Requires Android 10 or newer on a 64-bit ARM device (arm64-v8a).
- Storage: the APK is about 623 MB. The first launch unpacks Lean, the libraries every game
  uses and each game's own levels and modules (about 1.5 GB, in 10 to 20 seconds). The first
  time you open a game, the other libraries it needs are unpacked. With every game opened,
  the app takes about 3 GB.
- Each release has three files: the APK, `lean-offline-VERSION-source.tar.xz` and
  `lean-offline-VERSION-notices.txt`. The source archive has the app, Lean and the libraries
  linked into it, the client with its npm packages, and every game with its Lake packages,
  at the revisions built. The notices file has the license texts of every part, including
  the prebuilt Android libraries and the NDK's C++ runtime, whose source is not in the
  archive.
- Progress is kept on the phone. From the menu you can export the progress of the reading
  course and of the games you choose, and the console's sessions, to one file and import it again
  (Export progress, Import progress), here or on another device. An import is merged with your existing progress, or
  replaces it if you turn that off. Each game's progress is in the website's format, and a
  game's file from the website can be imported too. Where a game's levels differ between the website and the version in the app,
  progress may not line up.
- The app opens where you were: the level, world or game you last had open. The list of games and
  the Tutorial's list of lessons keep their place when you return to them.
- The phone's Back closes what is open (a menu, a dialog, the inventory) or goes one level up:
  from a level or a world to the game's map, from there to the list of games, from a lesson to
  the Tutorial's main page, and from the console to where you opened it. Only on the list of
  games it leaves the app, which stays as it is in the background.
- The inventory's links to the Mathlib documentation open in the app: it has doc-gen4's pages
  of the declarations and tactics the games link to, with their modules (searchable, with
  their math). Other pages of the documentation open online.

## How it works

- **Engine**: Lean v4.36.0, cross-compiled for Android arm64 with the NDK (`engine/`). The
  app starts `lean --server` as a child process.
- **Client**: the lean4game client, built from source with a few patches (`client/`). It
  runs in a WebView, served from the APK. `bridge.js` connects it to the app instead of to a
  server. Nothing listens on a network port.
- **Game server**: the app's Kotlin code (`android/`) does what lean4game's server does:
  it serves the game data and checks proofs with `Game.checkProof`. Levels with the same imports
  share one Lean document, so going to another level does not load the libraries again, and
  the next level is loaded ahead of time.
- **Documentation**: doc-gen4, the generator of the Mathlib documentation, documents the
  modules the games link to (`docgen/`).
- **Content**: each game is built with Lake (`content/`) and packed into compressed bundles
  that games share. To save space, the libraries keep every declaration but not the proofs
  of library theorems ([LICENSES.md](LICENSES.md#what-the-reduced-libraries-mean-for-checking)).

[IMPLEMENTATION.md](IMPLEMENTATION.md) has the design, and the results of every version.

## Desktop browser version

An experimental browser-only port is in [`web/`](web/README.md). It builds the desktop
lean4game interface with a matching WebAssembly Lean engine and local game libraries.
The output is static files for localhost or, after validation, static hosting. See
its README for build instructions and the current verification requirements.
`nix build .#web` includes all 19 games; `nix run .#web` serves them locally.
`nix build .#web-nng4` builds a smaller Natural Number Game bundle.
Libraries use a browser disk cache to reduce RAM use; the engine runs entirely
inside the browser and needs no external proof-checking backend.

## iPhone version

[`ios/`](ios/README.md) builds an app for your own iPhone or iPad, on GitHub or on any Mac with
Nix and Xcode. It is not in the App Store: you sign and install the file with your own Apple
account. It is new, and has not run on an iPhone yet.

## Building

On Linux (x86_64 or aarch64) with Nix and flakes:

    nix build .

builds the unsigned APK in `result/`. Both kinds of host build the same APK, byte for byte.
A build needs about 50 GB of disk and 16 GB of memory. On 16 cores it takes about 1¼ hours
on x86_64 and 1½ hours on aarch64. To sign the
APK with your own key:

    nix run .#sign -- lean-offline.apk --ks my-release.jks --ks-key-alias release

To check that a published APK is this build (it then differs only by its signature):

    nix run .#verify -- lean-offline-VERSION.apk

The published APKs are signed with the certificate whose SHA-256 is
`99ae6eb4ce37628d8eb8cf07ef1962bba41b5deb36da082d2a1297ede2ab2b31` (`CN=Lean Offline`).

[BUILDING.md](BUILDING.md) explains the build, how to check a published APK, and how to build
without Nix.

## Tests

- The JVM unit tests (`android/app/src/test`) run as part of the Nix build.
- `tools/replay_catalog.py` checks every selected game's authored reference through the
  packed libraries and the app's proof-checking API, plus empty/invalid proofs and revisits.
  Browser catalog tests can replay every level of selected games in a shared instance.
- `tools/run_gates.py` compares the reduced libraries with a normal build of each game. It
  installs the bundles the way the app does, then checks that both have the same
  declarations, apart from the proofs of theorems. In every level it checks the reference
  solution, part of it, wrong proofs and theorems the level does not allow, with both, and
  requires the same results. For 13 levels whose upstream reference solution does not
  complete, it uses a solution from `tools/level_fixtures.json` instead.
- With `--device-lean tools/device_lean.py`, `run_gates.py` tests the engine instead: Lean on an
  Android device checks every level as the app does, with the installed libraries, and must
  give the same results as Lean on the build host with the same libraries.
- `tools/device_test.py`, `ui_test.py`, `multigame_test.py`, `upgrade_test.py` and
  `progress_files_test.py` test the APK on an Android device or container. They drive the
  client through the WebView's debugging protocol, so they need a test build
  (`LEANAPP_WEBVIEW_DEBUG=true`).
- `tools/console_probe.py` uses the app's Lean on a device as the planned console would,
  and compares its answers with stock Lean (`--stock`).

## Documents

- [BUILDING.md](BUILDING.md): building the APK, with or without Nix.
- [LICENSES.md](LICENSES.md): the parts of the APK, their licenses and what the app changes
  in them.
- [PLAN.md](PLAN.md): the requirements and the research before the first version.
- [IMPLEMENTATION.md](IMPLEMENTATION.md): the design and the results of each version.

## License

This repository is under the MIT License ([LICENSE](LICENSE)). The APK also contains parts
under their own licenses, among them GPL-3.0 (the lean4game client, GameServer, Set Theory
Game) and LGPL-3.0 (GMP). See [LICENSES.md](LICENSES.md).

Lean Offline is an independent project. It is not affiliated with the Lean FRO, lean4game
or the authors of the games.
