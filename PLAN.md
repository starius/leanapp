# Lean Offline for Android — research and product plan

Research date: **2026-11-25**. Status: **planning and brainstorming; no app has been implemented or tested**.

This document records the product requirements, existing-project research, proposed architecture, content inventory, and work needed to establish feasibility. Findings come from source code and primary documentation. Recommendations and acceptance criteria below are proposals, not claims about a working application.

## 1. Requirements agreed in this conversation

The aim is to keep learning and using Lean away from a computer and an internet connection, with an experience approaching a desktop Lean workspace.

The user explicitly requires:

1. An Android application for learning Lean 4 through introductions, syntax explanations, reference material, exercises, and games.
2. **One complete installation containing the material and execution environment. No later downloads are required.** This overrides the earlier suggestion of downloading optional content packs.
3. The **broadest possible collection** of games and documentation. A small beginner-only release is not the chosen product scope.
4. Real offline proof checking and game feedback, including goals, errors, hints, and completion.
5. A **Lean REPL/console** for experimentation while learning.
6. **Compatible JSON game saves**, with import and export between the app and the existing games.
7. **Lean project import and export**, preserving useful interoperability with a PC.
8. A written plan in `/home/user/leanapp`; this phase is research and design, not implementation.

The internal technical prototype can be small. That is a way to establish feasibility before packaging the broad library, not a change to the requested final scope.

“Everything” needs a release boundary: each release should contain a documented snapshot of the available, redistributable Lean 4 learning collection and the games we have made compatible. The catalog must list omissions and reasons. It cannot honestly promise every future community project or every arbitrary desktop dependency.

## 2. Does this already exist?

**No verified project found meets the complete combination above. Several important pieces already exist, including an actual Android Lean editor.** This is a bounded research finding, not proof that no such application exists anywhere.

Search covered indexed Google Play and F-Droid results, GitHub projects and release pages, official Lean learning resources, and Lean community Android discussions. No matching complete Android learning distribution was identified. No candidate was installed or tested on a phone during this research.

| Existing project | What is already available | Gap relative to this app |
|---|---|---|
| [Lean Workbench for Android](https://github.com/richard-schmidt/LeanWorkbench) | Kotlin/Compose interface for proofs, goals, completions, files, and tactic steps. Its README describes real Lean and Mathlib checking on the same phone. | Requires separately installed Termux, the [LeanMCP bridge](https://github.com/richard-schmidt/LeanMCP), toolchains, packages, permissions, and pairing. It is not a bundled learning/game library. No published release was found on its release page. |
| [leanlab](https://www.leanlanguage.app/) / [source](https://github.com/Polylog-Labs/lean4-online) | Local browser WASM checking, 17 lessons, 61 examples, and a syntax reference. A useful learning-interface starting point. | First use downloads compiler/core files; Mathlib and arbitrary packages are not included. No verified single-install Android/offline distribution. |
| [Lean 4 in your browser](https://github.com/cauli/lean4-wasm-in-browser) | Browser-local Lean and ports of Natural Number Game, Real Analysis, and Manifold Adventure. | Not a verified complete offline Android installer. Asset caching alone does not establish offline first launch or all-game compatibility. |
| [Lean4Game](https://github.com/leanprover-community/lean4game) | The established game framework and a broad game ecosystem. | Standard deployment checks proofs through a backend. Its content and game logic need a local execution integration. |
| [lean4-android](https://github.com/saviorand/lean4-android) | NDK cross-compilation work targeting Android arm64. | The demonstration validates runtime operations, not a complete interactive Mathlib/game checker. It is porting groundwork. |
| [Lean offline bundle builder](https://github.com/leanprover-community/bundle) | Existing precedent for distributing Lean teaching projects and an editor for offline use. | Advertised desktop targets rather than Android; not the requested mobile collection. |

Two distinctions matter:

- **On-device computation is not the same as a complete offline application.** leanlab's [worker](https://github.com/Polylog-Labs/lean4-online/blob/main/runtime/lean.worker.ts) and the browser game's [verifier](https://github.com/cauli/lean4-wasm-in-browser/blob/main/src/game/useLeanGameVerifier.ts) include runtime-manifest fetching. Their source does not establish that a fresh install can launch without any network.
- **A local bridge is not a remote proof server**, but separately configuring Termux and a bridge still fails the requested installation experience. Lean Workbench provides useful phone interaction ideas without being the complete product.

Build on these projects where suitable. There is no reason to invent a prover or rewrite all existing courses. Reuse decisions must preserve each component's license and attribution.

## 3. Recommended direction

Build a **self-contained Android distribution** with:

- Kotlin/Jetpack Compose for the application shell, navigation, project management, and mobile controls.
- Packaged HTML/PDF readers for books and reference material, with all fonts, scripts, images, and search data included.
- A bundled local Lean engine supporting games, a stateful console, and project editing.
- A catalog of versioned content and dependency bundles, **all delivered during installation**. Bundles are an internal packaging mechanism, not a later-download feature.
- Durable local progress, compatible game-save JSON, and ordinary Lean project import/export.

**Preferred production direction: native Android arm64 Lean behind an application bridge.** The requested console and desktop-like project workflows make the full Lean frontend particularly valuable. This is an engineering recommendation, not a measured performance result. A complete native interactive checker has not been established by this analysis.

Before committing, compare native execution with the existing WASM approach on physical Android devices. Choose a production backend from measured correctness, compatibility, memory, startup, and maintenance costs. Do not silently substitute a remote checker if local execution is difficult.

## 4. What “offline” means for this product

The acceptance test starts with **airplane mode before the first app launch after installation**.

The installed app must be able to:

- Open every included lesson, book, syntax entry, and reference page.
- Search included documentation without a hosted search service.
- Start every included compatible game and check arbitrary player proofs locally.
- Show hints, goal states, errors, inventory restrictions, and progression.
- Start the Lean console; define values; inspect types; evaluate expressions; try proofs.
- Open and work on projects supported by the installed toolchains and dependencies.
- Save progress, restart, and recover without authentication or network checks.
- Import/export files through Android's document picker, including local/USB storage.

No first-run compiler download, package-manager update, remote font, CDN script, online license check, or account requirement may be necessary for those functions. Local extraction or indexing of already-installed assets is acceptable, provided it works without network and reports preparation honestly.

Optional future app updates may add material. The existing installed snapshot must remain useful indefinitely without accepting an update. Missing dependencies in an imported project must produce an actionable local explanation, not a hidden download attempt.

## 5. Learning and reference collection

Prefer complete versioned HTML books for navigation and search. Include available PDFs as an additional reading/export format. Executable examples need an associated Lean environment; being readable offline does not by itself make an example executable.

| Material | Proposed inclusion | Source and verified licensing evidence |
|---|---|---|
| **An Introduction to Lean 4**, the user's València course | Complete introductory book, linked syntax/proposition chapters, exercises, and solutions. Use the licensed PDF snapshot immediately; verify rights/version before repackaging the current HTML. | [Course](https://www.uv.es/coslloen/Lean4/), [requested chapter](https://www.uv.es/coslloen/Lean4/Leancap02.html), [PDF v1](https://zenodo.org/records/17079867). [Zenodo metadata](https://zenodo.org/api/records/17079867) identifies PDF v1 as CC BY 4.0. [Exercise repository](https://github.com/encosllo/IntroToLean4) has a [GPLv2 license](https://github.com/encosllo/IntroToLean4/blob/main/LICENSE). |
| **Lean Language Reference** | Full manual for supported runtime versions, including syntax and commands. | [Manual](https://lean-lang.org/doc/reference/latest/), [source/license](https://github.com/leanprover/reference-manual/blob/main/LICENSE): Apache 2.0. |
| **Theorem Proving in Lean 4** | Complete introductory proof book and runnable examples where the matched environment is available. | [Book](https://leanprover.github.io/theorem_proving_in_lean4/), [license](https://github.com/leanprover/theorem_proving_in_lean4/blob/master/LICENSE): Apache 2.0. |
| **Functional Programming in Lean** | Complete programming book, exercise sources, and examples. | [Book](https://lean-lang.org/functional_programming_in_lean/), [asset license](https://github.com/leanprover/fp-lean/blob/master/LICENSE-ASSETS): CC BY 4.0; retain separate bundled-font notices. |
| **Mathematics in Lean** | Complete reading material, exercises, solutions, and matched Mathlib environment. | [Book](https://leanprover-community.github.io/mathematics_in_lean/), [repository/license](https://github.com/leanprover-community/mathematics_in_lean/blob/master/LICENSE): Apache 2.0. |
| **Tactics, Lean API, and Mathlib API** | Full indexes and documentation for the installed versions; names, signatures, examples, and source links resolved locally. | [Tactic index](https://leanprover-community.github.io/mathlib4_docs/tactics.html), [Mathlib](https://github.com/leanprover-community/mathlib4), [doc-gen4](https://github.com/leanprover/doc-gen4). Mathlib and doc-gen4 have Apache 2.0 licenses. |
| **Additional community courses** | Extend the release inventory from the official resource directories, including advanced material after source/version/redistribution review. | [Official learning directory](https://lean-lang.org/learn/), [community learning directory](https://leanprover-community.github.io/learn.html). These are discovery lists, not blanket licenses for linked works. |

The València PDF is a September 2025 snapshot; the inspected HTML is newer. Do not describe them as identical. Saving only the linked chapter would also omit the course's shared rendering assets. Its exercise repository uses dependencies that need to be pinned before execution can be made reproducible.

Build rendered documentation on the development machine or CI. Ship the output; phones should not need the documentation build toolchain. Rewrite “try this” links to the local console/workspace. Mark genuinely external references as external while including the material needed for the lesson itself.

## 6. Games catalog and compatibility

Use the current [Lean4Game repository catalog](https://github.com/leanprover-community/lean4game#contact) as the initial breadth target, then expand through discovery. It lists these eleven games; this table is an inventory for integration, **not a claim that any already works in the proposed app**.

| Game | Repository | Planning status |
|---|---|---|
| Knights and Knaves | [Source](https://github.com/jadabouhawili/knightsandknaves-lean4game) | Include in source/dependency/content audit. |
| Linear Algebra | [Source](https://github.com/zrtmrh/linearalgebragame) | Include in audit and heavier-mathematics tests. |
| Logic | [Source](https://github.com/trequetrum/lean4game-logic) | Integrate; MIT license verified. |
| Natural Number Game | [Source](https://github.com/leanprover-community/nng4) | Early engine validation candidate; Apache 2.0 verified. |
| Real Analysis | [Source](https://github.com/alexkontorovich/realanalysisgame) | Audit upstream and existing browser port for semantic parity. |
| Reintroduction to Proofs | [Source](https://github.com/emilyriehl/reintroductiontoproofs) | Include in audit. |
| Robo / Scribble | [Source](https://github.com/hhu-adam/robo) | Required target from the original discussion; source analysis already available. |
| Set Theory | [Source](https://github.com/djvelleman/stg4) | Integrate; GPLv3 verified. |
| Number Theory | [Source](https://github.com/k88-b/numbertheorygame) | Include in audit. |
| Introduction to Program Verification | [Source](https://github.com/GitHubAvailable/ProgramVerificationGame) | Include in audit; check special execution requirements. |
| Hilbert Geometry | [Source](https://github.com/mmasdeu/geometry) | Include in audit. |

Also investigate the browser project's Manifold Adventure and other community games. Keep a release catalog recording game revision, language, runtime, tested level count, save format, and any unsupported features.

Individual game licenses differ. Robo's [game license](https://github.com/hhu-adam/Robo/blob/main/LICENSE) is Apache 2.0, while its [images](https://github.com/hhu-adam/Robo/blob/main/images/LICENSE.md) are CC BY 4.0. The [Lean4Game engine](https://github.com/leanprover-community/lean4game/blob/main/LICENSE) is GPLv3. Carry the appropriate notices with the actual bundled components.

**Version compatibility is the main catalog problem.** Inspected toolchain files differ: [NNG](https://raw.githubusercontent.com/leanprover-community/NNG4/main/lean-toolchain) uses 4.36.0, [Logic](https://raw.githubusercontent.com/Trequetrum/lean4game-logic/main/lean-toolchain) 4.7.0, [Set Theory](https://raw.githubusercontent.com/djvelleman/STG4/main/lean-toolchain) 4.23.0, and [Mathematics in Lean](https://raw.githubusercontent.com/leanprover-community/mathematics_in_lean/master/lean-toolchain) 4.34.0. The local Robo checkout pins 4.35.0. These are observed snapshots, not permanent version promises.

Prefer validated migrations to a small number of compatible toolchain families to avoid duplicating enormous library trees. Where migration would change content or require excessive work, bundle the needed older compatible environment. Never load artifacts from arbitrary versions into one Lean process and assume they work.

## 7. Runtime architecture

| Approach | Benefit | Work or limitation | Proposed role |
|---|---|---|---|
| **Native Android Lean through NDK/JNI** | Fits project files, local compilation, console sessions, and Android lifecycle integration. | Must demonstrate the full frontend, tactics, module loading, and Mathlib on Android; a runtime demo is insufficient. | Preferred direction, subject to proof-of-concept results. |
| **WASM in an app-local WebView** | Existing browser Lean and game work can be reused. | Test shared memory, worker startup, imports, filesystem access, memory and WebView provider support on real phones. | Comparative prototype and possible alternative. |
| **Termux/Linux environment plus app** | Existing Lean Workbench/LeanMCP demonstrates an adjacent workflow. | Requires another environment and setup; does not meet the agreed installation experience. | Research reference, not the proposed user setup. |
| **Remote checking** | Avoids device-side compiler work. | Cannot work offline. | Excluded from the required functionality. |

The [native port](https://github.com/saviorand/lean4-android) targets Android arm64 with a Lean 4.33 toolchain. Its probe is not evidence that Robo or arbitrary projects run. The [small Compose demonstration](https://github.com/saviorand/lean-android-compose) explicitly omits the Lean compiler/elaborator; its advertised size must not be used to estimate this application.

Likewise, ordinary Linux ARM64 artifacts are not automatically Android-compatible. Android's libc/loader and target ABI must be accounted for; the [Termux execution-environment documentation](https://github.com/termux/termux-packages/wiki/Termux-execution-environment) explains the distinction.

The browser port uses a [Lean 4.33 fork and matching library artifacts](https://github.com/cauli/lean4-wasm-in-browser/blob/main/deploy/DEPLOY.md). Reusing it for another Lean version requires porting and rebuilding, including matching artifact formats and architecture. Treat its runtime as a starting point, not a universal binary.

Android's current [WebView isolation API](https://developer.android.com/reference/androidx/webkit/Profile#setCrossOriginIsolatedAllowlist(java.util.Set)) makes shared-memory support a capability to detect and test. Do not assume desktop Chromium behavior, or categorically assume every WebView lacks support.

```mermaid
flowchart TB
    UI[Android learning app] --> Books[Local books and reference search]
    UI --> Games[Game interface]
    UI --> Workspace[Projects and Lean console]
    Games --> Adapter[Game and document adapter]
    Workspace --> Engine[Restartable local Lean engine]
    Adapter --> Engine
    Engine --> Libraries[Installed toolchain and library artifacts]
    UI --> State[Local progress, sessions and project files]
    UI --> Files[Android file import and export]
```

Keep the engine outside the UI thread, preferably in a restartable service/process for the native implementation. Store source/progress before expensive work. Android can reclaim processes; the [process lifecycle documentation](https://developer.android.com/guide/components/activities/process-lifecycle) makes clear why a warm engine must be an optimization rather than the only copy of user state.

Expose operations such as opening a document or level, updating proof text, retrieving goals/diagnostics/hints, checking completion, executing console commands, building project modules, and cancelling work. Use request IDs and document versions so stale results cannot overwrite newer edits. Keep the interface independent of the chosen backend during the feasibility phase.

## 8. Lean REPL, console, and scratchpad — required

Provide a real stateful Lean session, with multiline input, command history, outputs, errors, reset, and undo/backtracking. Definitions entered in one command must be available in the next.

Example acceptance sequence:

```lean
def double (n : Nat) := n + n
#eval double 21
#check double
#print double
example : double 3 = 6 := by
  rfl
```

The console should show `42`, type information, the definition, and the proof result from Lean itself. It must also handle invalid commands, incomplete proofs, Unicode input, and cancellation without losing the session's source.

The [community Lean REPL](https://github.com/leanprover-community/repl) is a concrete starting point for persistent command environments and diagnostics. [Lean's interactive-command reference](https://lean-lang.org/doc/reference/latest/Interacting-with-Lean/) covers operations such as `#check`, `#eval`, and `#print`.

Proposed capabilities:

- A console for incremental commands and a multiline `.lean` scratchpad for ordinary source editing.
- An environment selector: Lean core, an installed Mathlib version, an imported project, or a game's installed libraries.
- “Try in console” on examples, syntax entries, theorem references, and game documentation.
- Cursor-sensitive goals, diagnostics, completions, and hovers in the scratchpad/project editor through a local Lean language-service integration.
- Proof exploration that can show intermediate goals; a completed theorem is committed to the session only after actual checking.
- Sessions saved as source cells plus imports and exact toolchain identity; export to ordinary `.lean` source.
- Independent game and console environments: experimenting must not accidentally complete levels or alter their allowed inventory.

The REPL uses process-local environment/proof handles; they cannot be used as durable save IDs. [Its implementation](https://github.com/leanprover-community/repl/blob/v4.35.0/REPL/Main.lean) and [snapshot code](https://github.com/leanprover-community/repl/blob/v4.35.0/REPL/Snapshots.lean) are version-specific. Restore declaration state from saved source or compatible checkpoints; do not automatically replay arbitrary `#eval` IO side effects. Import changes may require a fresh session and replay of declaration cells.

A Lean console does not automatically provide an OS terminal. Interactive stdin programs need an explicit input/output design; external shell tools and native C/FFI compilation need additional support. They should not be silently promised by calling the feature a REPL. Normal Lean definitions, evaluation, theorem checking, and project source editing are required.

## 9. Game saves and PC interoperability — required

Game progress must use the existing games' actual JSON interchange format. “Our app exports some JSON” is not enough.

Source inspection found two concrete save generations:

| Source snapshot | Public single-game export | Level proof representation |
|---|---|---|
| Robo's pinned engine, `9f0aadcc19cb9edc808ff29f38210cac3eec20d6` | Bare `GameProgress` object. | `code: string`, plus selections, completion, and revealed-hint rows. |
| Newer local engine snapshot, `da688a386eb22e8f9908b8384aeac0bd2571f71c` | Still a bare single-game object. | `proof: string[]`; each step may contain several lines. Its importer also accepts legacy `code`. |

The pinned [exporter](https://github.com/leanprover-community/lean4game/blob/9f0aadcc19cb9edc808ff29f38210cac3eec20d6/client/src/components/popup/erase.tsx#L14-L20) and [importer](https://github.com/leanprover-community/lean4game/blob/9f0aadcc19cb9edc808ff29f38210cac3eec20d6/client/src/components/popup/upload.tsx#L34-L55) operate on the selected game. The exported payload contains no game ID or schema-version field. The browser's internal `{ "games": { ... } }` storage wrapper is **not** the normal downloadable save format. A filename is useful context, but cannot reliably prove which game an arbitrary import belongs to.

An illustrative legacy-format save, following the [pinned schema](https://github.com/leanprover-community/lean4game/blob/9f0aadcc19cb9edc808ff29f38210cac3eec20d6/client/src/store/progress-types.ts#L1-L41):

```json
{
  "inventory": ["tauto", "rfl"],
  "difficulty": 2,
  "readIntro": true,
  "typewriterMode": true,
  "data": {
    "Logo": {
      "readIntro": true,
      "2": {
        "code": "rfl\n",
        "selections": [],
        "completed": true,
        "help": []
      }
    }
  }
}
```

The newer [schema/converter](https://github.com/leanprover-community/lean4game/blob/da688a386eb22e8f9908b8384aeac0bd2571f71c/client/src/state/progress-schema.ts#L23-L84) groups indented source lines into proof steps and normalizes whitespace. This is not a lossless text conversion. Its presence in a source snapshot does not establish which format the public website currently deploys. Support explicit format adapters and preserve the imported original.

Implementation rules:

- Keep a canonical representation compatible with the appropriate upstream Lean4Game version.
- Preserve game/world/level identities, proof text, progress, inventory, difficulty, and hint/help state where represented upstream.
- Keep Android-only information such as UI preferences or bookmark metadata outside the upstream save payload.
- Preserve supported unknown fields so a round trip does not discard newer upstream data unnecessarily.
- Validate imports, retain a backup, and make merge/replace behavior explicit. Do not silently overwrite existing progress.
- Preserve upstream game identity across PC and phone; display-name changes must not create a new save identity.
- If migrating a game version, retain original IDs or provide a tested mapping. JSON schema compatibility alone cannot make changed level semantics identical.
- Import into an explicitly identified game because the standard payload lacks an ID. Keep detected save generation and game revision in the app's own metadata.
- Export the selected compatible generation: `code` for the older client, `proof` for the newer client. A proof-array-only export cannot be assumed to work in an older client.
- Treat a saved `completed` flag as progress data, not fresh mathematical verification; recheck a loaded proof in the matching local environment when verifying it.

Required interoperability tests: export from the web game and import on Android; continue a proof; export back; reopen in the same web-game version; check code, completion, inventory, hints, difficulty, and Unicode. Test partial levels, multiple worlds, older saves, and an invalid import. Use real upstream export fixtures rather than relying only on the illustrative example above. Explicitly test how revealed-hint and selection indices map between source lines and multiline proof steps. Include mixed-case game IDs and the newer [ID migration behavior](https://github.com/leanprover-community/lean4game/blob/da688a386eb22e8f9908b8384aeac0bd2571f71c/client/src/state/progress-migration.ts#L9-L82).

A separate full-app backup may include multiple games, projects, sessions, and bookmarks. It should contain standard per-game JSON files alongside app metadata, without replacing the interoperable web-save export.

## 10. Lean projects: import, edit, build, export — required

The workspace should support folders and multiple `.lean` files, including imports between project modules. It should create new projects from bundled templates and import existing ones from the Android document picker.

Proposed interchange:

- Import/export a single `.lean` file for small experiments.
- Import/export a ZIP containing a normal Lean project directory.
- Preserve `lean-toolchain`, `lakefile.lean` or `lakefile.toml`, `lake-manifest.json`, source layout, documentation, and relevant project assets.
- Preserve the source project as the interchange format. Reconstruct target-specific build outputs rather than treating desktop binaries as portable.
- Offer a source-dependency archive when a project needs vendored dependency sources, keeping the dependency lock information. Android build artifacts are not a substitute for desktop artifacts.
- Use Android's Storage Access Framework so files can move through local storage, USB, or another document provider without requiring the app's own cloud service.

On import, inspect the requested Lean version and locked dependencies. Resolve only from installed compatible runtimes/libraries or dependency sources already included in the import. No `lake update`, automatic toolchain fetch, or network fallback is allowed during offline use.

Use app-managed local package overrides to map exact dependency revisions to installed directories while leaving the original desktop configuration intact. [Lake 4.35 documents](https://lean-lang.org/doc/reference/4.35.0/Build-Tools-and-Distribution/Lake/) `--packages=FILE` and `.lake/package-overrides.json` for this purpose. Its `--no-cache` option only disables cloud build-cache retrieval; it is not a complete offline switch. Network exclusion must also cover dependency resolution and custom build/configuration code.

If the environment is unavailable, retain the project for reading/editing/export and clearly identify exactly what prevents checking. The broad bundled collection should make the supported range useful, but arbitrary PC projects can depend on unknown packages, other Lean versions, external executables, platform libraries, or remote services.

For the first complete application, target normal Lean source elaboration and multi-file mathematical projects using the bundled libraries. Audit Lake-driven builds separately: compiling Lean files into local checked modules is different from supporting every custom Lake build script, C plugin, native executable, or shell dependency. Define and test the supported project profile rather than claiming universal desktop equivalence.

The project console should offer file/target selection, incremental module checking, streamed build output, clickable diagnostics, and cancellation. Preserve relative paths because they determine [module imports](https://lean-lang.org/doc/reference/latest/Source-Files-and-Modules/). Exclude generated `.lake/build` and Android absolute paths from the default portable source export. A complete dependency-source archive may also include transitive locked package sources, local path dependencies, and portable overrides, but the destination still needs the matching compiler. [Foreign-function projects](https://lean-lang.org/doc/reference/latest/Run-Time-Code/Foreign-Function-Interface/) additionally need compatible native libraries and build tools.

Maintain an autosaved working copy and use explicit export/save-back actions. Preserve user files and non-Lean assets; do not silently rewrite dependency versions to make a project compile. Game saves remain separate from project archives, with an optional “open this proof as a project” conversion.

## 11. How Robo and Lean4Game fit

The earlier source analysis examined `/home/user/Robo/in-browser` and the exact engine pin `9f0aadcc19cb9edc808ff29f38210cac3eec20d6`, rather than assuming the latest engine has the same architecture.

At that pin, the browser uses WebSocket communication, and the relay starts native `lake serve`. More significantly, the [relay](https://github.com/leanprover-community/lean4game/blob/9f0aadcc19cb9edc808ff29f38210cac3eec20d6/relay/src/serverProcess.ts#L255-L353) constructs the imported level document with `LevelScope` and `Runner`, adds difficulty/inventory, and translates source positions. The local adapter must preserve this behavior and the game proof-state RPC, not merely replace the network connection.

Robo's active game code has custom `simp`, `ring`, induction, constructor behavior, and matrix presentation. A generic Lean example checker alone does not preserve those semantics. Its shared metadata imports broad mathematical libraries even for early levels; see [local imports](/home/user/Robo/in-browser/Game/Metadata/FromMathlib.lean:20).

Prototype with the actual Robo environment: show the initial goal in Logo level 2, accept `rfl`, reject invalid input, preserve hint behavior and disabled tactics. Then check automation, custom simplification, induction, intermediate goals, and matrix levels. These are representative engineering checks before the full catalog validation.

## 12. Packaging, storage, and installation

Every release needs a complete bill of materials: app code, native/WASM engines, all required library artifacts, games, books, search indexes, fonts, images, translations, licenses, and examples. Each item should record exact revision, checksum, toolchain/ABI compatibility, and license notices.

Suggested internal manifest fields:

| Field | Purpose |
|---|---|
| Content ID, revision, language | Stable identity and reproducible release contents. |
| Lean build, runtime ABI, engine/REPL revision | Select a compatible execution environment. |
| Mathlib and dependency revisions/hashes | Prevent mixing incompatible artifacts. |
| Game adapter and save-format version | Preserve game semantics and interchange. |
| Entry modules and asset list | Complete offline dependency closure. |
| Compressed, installed, and preparation sizes | Explain actual storage requirements. |
| Attribution/license files | Keep provenance with the distributed content. |
| Tested status | Distinguish playable, readable, editable, and executable material. |

Share identical dependencies across games only when their exact compatible artifacts match. Load one active environment at a time where possible. A large installed library need not all be resident in RAM.

Use persistent app storage for progress and any extracted required artifacts, not an evictable cache as their only copy. [Android storage documentation](https://developer.android.com/training/data-storage/app-specific) distinguishes persistent files from cache and notes that app-specific files are removed on uninstall; provide export/backup accordingly. Bundled assets should remain available for local reconstruction if extracted data needs repair.

Serve HTML through an app-local origin such as [WebViewAssetLoader](https://developer.android.com/develop/ui/views/layout/webapps/load-local-content), with resources packaged locally. This supports browser-style asset loading without a remote host. Verify search, math rendering, workers, and links against that origin.

Distribution options:

1. **Self-contained signed APK**, if the measured artifact and Android installer constraints permit it. The user can transfer and install it before going offline. This is the simplest initial delivery to evaluate.
2. **Google Play App Bundle with install-time assets**, if store delivery is desired. All required assets must arrive as part of installation; `fast-follow` and `on-demand` delivery do not satisfy the requirement. [Android documents install-time availability](https://developer.android.com/guide/playcore/asset-delivery/integrate-java).

As checked on 2026-11-25, [Google Play's size page](https://support.google.com/googleplay/android-developer/answer/9859372?hl=en) specifies a 4 GB cumulative compressed limit for modules plus install-time asset packs, a 500 MB base-module limit, and a 1.5 GB individual asset-pack limit. These are distribution constraints, not an estimate of this application's size, and must be rechecked before publishing. If the complete collection does not fit, the plan must address delivery or dependency deduplication explicitly; it must not quietly switch to later downloads.

No trustworthy total size or Android RAM requirement can be quoted yet. Measure compressed delivery, installed files, extraction overhead, temporary build space, and peak process memory separately. A browser compiler download number or a trimmed native demo size does not estimate a full multi-version Mathlib/game collection.

## 13. Mobile experience

| Area | Intended experience |
|---|---|
| Learn | Guided routes, complete books, runnable examples, bookmarks, resume reading. |
| Games | Search/filter the full installed catalog; resume progress; import/export compatible saves. |
| Reference | Local full-text/name search; syntax, tactics, declaration signatures, and relevant version. |
| Workspace | Projects, files, console sessions, diagnostics, goals, local builds, import/export. |
| Library/About | What is installed, versions, storage, source attribution, release contents, backup. No required-download screen. |

Use an input row for symbols such as `∀`, `∃`, `→`, `↔`, `∧`, `∨`, `¬`, and `ℕ`, along with Lean abbreviation expansion. Support indentation, selection, undo, multiline proofs, and external keyboards. On a phone, let users switch rapidly between code, goals, and explanation; on tablets offer a split layout. Avoid squeezing a desktop IDE into a narrow screen.

Local search should cover prose and declaration names/signatures. An online natural-language theorem-search service is not an offline feature. A local formal-search engine can be added if its index/runtime fits; ordinary useful offline lookup must not depend on it. No AI model is required for genuine Lean checking.

## 14. Development plan and decision gates

**Phase A — inventory and reproducible snapshots**

- Record the complete target catalog, source revisions, licenses, translations, and toolchain requirements.
- Identify the minimal number of compatible runtime/library families after realistic game migrations.
- Inspect exact game-save import/export formats and project archive requirements.
- Produce a size inventory from actual build artifacts before committing to a distribution channel.

**Phase B — engine and workspace feasibility**

- Establish a native Android build capable of elaborating new input, rather than only running precompiled Lean code.
- Compare with the existing WASM runtime on representative physical devices.
- Demonstrate a stateful console, one imported multi-file project, and one real game with goals/hints.
- Test invalid proofs, `sorry`, cancellation, engine restart, and first-launch offline behavior.
- Choose the engine and supported device baseline from results. Do not proceed on the assumption that a successful desktop or emulator run proves phone usability.

**Phase C — broad offline library and application shell**

- Bundle the complete selected reading collection, local search, fonts, math rendering, and references.
- Implement mobile editing, console sessions, persistent files, and project import/export.
- Provide syntax/example-to-console links with the correct environment.
- Integrate the native file picker and backups.

**Phase D — game coverage and save interoperability**

- Integrate the catalog by compatible engine families; preserve upstream proof and hint behavior.
- Migrate games where justified and record changes.
- Verify web-to-Android-to-web save round trips using actual fixtures.
- Run reference solutions and negative cases across every included level; investigate differences rather than checking only that the UI opens.

**Phase E — complete-install release validation**

- Package the broad collection with no post-install fetches.
- Test initial offline launch, reboot, force-stop, worker/service death, and continued play.
- Test import/export on a PC and phone, including Unicode, directory structure, changed proof files, and incompatible dependency reports.
- Measure installation success, storage, cold and warm checking latency, memory, and sustained use on the supported device range.
- Publish the exact content/compatibility matrix and known omissions with the release.

No development timeline is asserted yet. The dominant unknowns are full native frontend support, game-version migration, the combined artifact size, and real-device performance. These require technical experiments before a reliable estimate.

## 15. Release acceptance criteria

- [ ] Airplane mode before first launch: all included reading material opens and search works.
- [ ] Every advertised playable game checks proofs locally and retains its hints/restrictions/completion behavior.
- [ ] No proof is accepted solely because it matches a canned answer or has no displayed goals; completion uses the proper Lean/game checks.
- [ ] The console retains definitions between commands and supports evaluation, inspection, proofs, history, reset, and recovery.
- [ ] A project with multiple Lean modules can be imported, edited, checked, and exported in ordinary desktop-compatible source form.
- [ ] Unavailable toolchains/dependencies are reported precisely without network requests or source loss.
- [ ] Game JSON survives web/app round trips in each supported save-format family.
- [ ] Proof text, saved progress, and projects survive process death; app uninstall behavior is explained and export is available.
- [ ] All required rendering assets, libraries, indexes, examples, and licenses are inside the installation.
- [ ] The full installer and installed footprint fit the chosen delivery path and supported devices.
- [ ] Unsupported catalog items and desktop features are disclosed, rather than presented as working.

## 16. Remaining product decisions

Already decided: Android; complete install; no later downloads; broad collection; REPL; compatible JSON game saves; Lean project interchange.

Still open:

- Target phone/tablet models, minimum Android version, available RAM, and acceptable installation size.
- Whether direct APK distribution, Play Store delivery, or both is desired.
- Preferred reading/UI languages and which available translations should be installed.
- Whether terminal-style interactive stdin and general native-program compilation are required beyond Lean's learning console and project checking.
- Whether project interchange should additionally preserve Git history or focus on source/dependency archives.
- App name, visual design, and release licensing strategy after component choices.

These questions do not prevent planning the required offline architecture. They should guide the feasibility measurements and the first concrete prototype, without weakening the requirements already selected.
