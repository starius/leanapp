# Lean Offline 0.10.0: Lean reader and missing HHU courses

The Android and desktop editions share a 48-lesson Lean reading course and
22 games with 1,772 levels. Code and content were built from commit
`9f431a4`, following `e176fe7` and `3fdc898`. This record adds verification
and delivery metadata. No push or deployment was performed.

## Deliverables

| File | Bytes |
| --- | ---: |
| `/home/user/leanapp/build/lean-offline-0.10.0.apk` | 622,562,875 |
| `/home/user/leanapp/build/lean-offline-desktop-0.10.0.zip` | 1,199,972,911 |
| `/home/user/leanapp/build/lean-offline-0.10.0-notices.txt` | 827,098 |

The APK is signed with the existing release key. Its certificate SHA-256
is `99ae6eb4ce37628d8eb8cf07ef1962bba41b5deb36da082d2a1297ede2ab2b31`.
Signature, alignment and comparison with the unsigned package passed.
The package is `app.leanoffline`, version `0.10.0`, code `23`, arm64-v8a,
minimum SDK 29 and target SDK 36. Gradle release assembly and
`testReleaseUnitTest` passed.

The ZIP contains 8,030 files; its CRC check passed. No linked directory was
omitted while archiving. APK/web parity checked the 22 catalog entries,
groups, source pins, options, libraries and credits; 7,677 game JSON,
source and image files and all 13 reader assets matched.

The ready desktop directory is
`/home/user/leanapp/build/lean-offline-desktop-0.10.0`. Start its static
server with:

```sh
python3 /home/user/leanapp/build/lean-offline-desktop-0.10.0/serve.py /home/user/leanapp/build/lean-offline-desktop-0.10.0
```

The server only serves files. Lean runs in browser WebAssembly. The web
output is `/nix/store/14v8qf8llp2r81wvyzi8b3j5wsa341w1-lean-offline-web`.
Artifact hashes, build commands, output paths and evidence hashes are in
[the machine-readable record](release-0.10.0-2026-12-24.json).

## Added material

The reader appears before the games and follows AnTT Reader's reading
style. It has 44 core and four optional lessons, 93 exercises, three
progressive hints per exercise, wrong-answer feedback, 56 Inventory terms,
notes, review, bookmarks and progress import/export. It grades the
bundled reading answers and fragments; arbitrary proofs use the games or
console. All ten languages are available. Opening the reader starts no
Lean engine and requests no proof libraries.

The missing public HHU cards were Probability, Real Analysis and Verbose
Reintroduction to Proofs. They add 121, 139 and 158 exercises, respectively.
The two editions of Reintroduction are adjacent; Probability precedes
Game Theory and Real Analysis precedes Vector Calculus. All three have
covers and ten-language content in the shared catalog. See the
[catalog and source review](hhu-catalog-2026-12-24.md).

Probability is an offline proof adaptation of its original Verso/REPL
course. Twenty draggable boards become worked examples or truth tables;
four separately scored quizzes become proof exercises. Their proof goals
can reveal choices. This does not reproduce the original graphical play.

The Real Analysis port completes sixteen files with admitted or incomplete
proofs and makes the existing open-ball lemma playable. All 138 original
game statement signatures remain; the plain open-ball declaration becomes
a statement with the same assumptions and conclusion. Compiled technical
estimates retain the substantive learner arguments. The scoped hint and
sample-proof elaborators address WebAssembly stack limits; ordinary
learner sequences retain Lean's usual elaboration. The final comparison
found identical theorem, proof and all 51 capstone hint expressions/goals
and ordered texts/flags with sample iteration enabled or disabled.

Seven shared, ten-language teaching corrections clarify exact theorem
claims, repair formulas and explain the right-endpoint integral model.
The general tagged-partition Riemann criterion is outside that model.
The [language review](hhu-translation-review-2026-12-24.md) records the
contextual corrections and remaining review limits.

## Verification

All 418 new exercises passed native authored references, empty submissions
and incorrect submissions. A first-level revisit passed in each game. The final Nix analysis output passed
all 139 references and negatives across 44 worlds. Its audits checked 194
reachable modules, 83 standard-only axiom probes, 35 partial-proof states,
936 messages in nine translated catalogs, an acyclic progression and no
inventory findings. Regeneration expanded 114 inventories with 23 new or
earlier entries and no removals.

Chromium 159 checked the following browser scopes:

- Verbose: 34 boundary references across 17 worlds; four UI paths with
  25 commands, optional reveals and saved-help revisit.
- Probability: 16 boundary references and four UI paths with 15 commands,
  worked tables, optional reveals and revisit.
- Analysis: seven repaired canonical references and five canonical UI
  paths with 46 commands and 49 individually revealed hints. A separate
  capstone path completed 43 commands and 44 reveals under renamed
  binders. Recorded runs cover 24 distinct analysis references, including
  all 17 newly completed/repaired objectives.

The proof/UI request recorders reported local-only requests. Final web
comparisons matched the tested engine, client, game, source, metadata,
runtime and packs. The complete Verbose comparison checked 104 packs,
29,980 payload files and all 17,088 required files across 3,620 modules.
Probability's only compared metadata difference was its corrected credits.

Reader checks passed all 930 question/language combinations, root and
headerless subpath hosting, copying and restored copied labels, notes and
backup flows, mobile layout, and 478 Korean/647 Chinese glyph checks.
The Android bridge was exercised with the real bridge script and a mocked
host. All 70 mathematical passage/language expansions matched both the
final shared content and production web. The release link and all 13
reader hashes matched the tested output. The 44 root and 19 subpath static
404s were optional game locale lookups; no reader asset failed.

Nix catalog checks passed 93 tests; web checks passed 45 JavaScript and
30 Python tests. These checks and Gradle unit tests are distinct from
Android device execution.

## Resource observations and limits

Lean remains memory-heavy. Late analysis capstone samples were
4.64–4.83 GiB PSS for the dedicated Chromium process tree. The long
Verbose run with CDP network tracking and temporary Runtime/Log inspection
sampled up to 10,931 MiB PSS; older worker targets remained visible.
A separate two-level real UI session with page-only CDP and no worker
inspector sampled up to 5,793 MiB PSS and 6,459 MiB summed RSS. Its
211 complete samples had a median interval of 0.906 seconds. PSS apportions
shared pages; summed RSS double-counts them.

That short UI session took 196.778 seconds from browser creation through
client exit, including instrumentation pauses. Screen-to-saved-success
intervals were 92.474 and 61.838 seconds. The longer reference timings
include several proof requests, navigation and concurrent build work.
These are not single Lean startup measurements. Different workloads,
instrumentation and sampled maxima do not establish a normal peak or the
cause or absence of a memory leak. No RAM improvement is claimed.

An extra direct API observation stalled for roughly 120 seconds during
library access and then reported a missing `Game.checkProof` method before
the second world's goals. Its cause remains unresolved. A fresh real UI
path, using the visible relaxed game rule to skip prerequisites, completed
both selected levels and persisted their proofs without that error. The
failed probe and successful reproduction are retained separately in the
machine-readable record; no product change was inferred from the outlier.

Browser proof coverage is selective, not all 1,772 levels. The previous
[0.9.2 Microeconomics Choice/4 stack limitation](release-0.9.2-2026-12-22.json)
was not fixed or revalidated in this release. No Android hardware or
emulator execution, independent native-speaker certification or classroom
review is claimed. Some long translated narration remains machine drafted.
