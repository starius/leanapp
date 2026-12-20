# Game Theory and Bitcoin teaching revision: 0.9.1

All 83 Game Theory and 82 Bitcoin lessons now explain their subject concepts,
notation and function arguments before asking students to use them. The courses
assume basic Lean and no previous study of the subject or another game. Early
lessons include Lean reminders; later lessons build on their own prerequisites.

Game Theory starts with an explained payoff table and a worked lookup before
asking about another cell. Bitcoin explains bytes as base-256 digits, the width
and value arguments of `little`, and how `500 = 244 + 1 * 256` becomes `[244, 1]`
with the low byte first. Subsequent worlds introduce their representations and
assumptions locally. The [teaching review](course-teaching-review-2026-12-20.md)
records the first-use checks for all 35 worlds.

At each of 535 authored proof checkpoints, a conceptual hint appears first.
Two optional hints move toward a method and then a concrete next command. They
follow intermediate goals, branches and student-chosen names. The courses have
1,605 such hint entries. This coverage concerns the authored paths; arbitrary
alternative proofs can have different intermediate goals.

All 165 statement declarations and 35 underlying model/protocol source files
are byte-identical to `cc1a226`. The teaching revision preserves the mathematical
claims, model assumptions, course identities and saved-progress level IDs.

## Translations and layout

Both courses remain available in English, German, Spanish, French, Italian,
Korean, Brazilian Portuguese, Russian, Ukrainian and Chinese. The 18 translated
catalogs contain 15,516 nonempty entries, including 13,365 new translations and
2,151 exact retained translations. Code, interpolated names, markup, tables and
numeric cells were checked. All 4,878 native-to-localized hint comparisons
passed, including renamed-variable paths. Final browser dictionaries match the
PO catalogs exactly. Review was contextual and technical, with Codex and Astra
6.3 Ultra; native-speaker review remains pending.

Real Russian and Ukrainian browser checks caught overflowing table headings.
The shared Markdown renderer now wraps table cells and uses compact padding and
borders. The fix builds into both Android and desktop. Both opening tables fit
the 1440-pixel desktop interface and the mobile interface at 390 pixels in all
three tested languages. Mobile checks used the signed APK's exact JavaScript
and CSS in Chromium; all 71 client assets matched. No Android device was tested.
Forcing the desktop interface into 390 pixels leaves a 46-pixel chat pane and
still overflows. That stress case is separate from the mobile layout.

## Verification

- Native Lean passed all 165 references, empty and invalid submissions at every
  level, and revisits. Inventory audits found no missing items. Interpreted IR
  audits found zero missing callees.
- Native hint replay checked all 535 unfinished checkpoints and executed each
  final suggested command. Localized replay added the nine-language checks.
- Chromium 159 completed all 82 Bitcoin and all 83 Game Theory references in
  the final continuous-per-game replay, with empty/wrong checks at every world
  start, revisits and only local HTTP requests. Separate Game Theory world
  replays also passed. Their initial interrupted attempts remain recorded.
- Final English, Russian and Ukrainian interface runs each passed six lessons,
  14 active states, 28 individual hint reveals, two intentional failed commands
  with help preserved, and a saved-proof/help revisit: 84 reveals in total.
- Console evaluation, persistent definitions, Undo, Stop, reload and explicit
  Continue passed on the final bundle. Clipboard copying, its brief visible
  indication, selection/control exclusions and denied-write fallback passed.
- Nix web, APK, signing-tool and catalog/web checks passed, including Android
  unit checks. Worker tests cover shutdown ordering, timeout, stale callbacks
  and cancellation during reads, replacement and pending RPC responses.
- All 19 APK/web catalog entries match, including order, groups, source pins,
  options, libraries and credits; 5,929 JSON/source/image files match. The ZIP
  contains 6,221 unique files and passes a complete CRC check.

Browser proof replays used an English validation bundle. Its 36,296 indexed
files, 409 course source/level-metadata files, engine binaries and runtime scripts
were compared with the final release. The only differing indexed metadata was
the two catalog tiles' expansion from one to ten languages. Final translated
interface checks ran against the actual release store.

## Resource limits

The browser now requests termination of owned threads and I/O workers before
replacing an engine, with a bounded fallback. Canceled work cannot start an
obsolete worker or cancel the next proof. Matching imports continue to share a
worker across worlds. Restarting at every world did not resolve the resource
problem and added cold starts, so that experiment was discarded. Importing the
whole compiled game was also rejected because it changes declaration visibility.

Memory optimization remains unfinished. The successful 165-level replay sampled
a largest-renderer RSS peak of **6.993 GiB** and an all-renderer peak of
**7.278 GiB**, without forced garbage collection. Sampling was every 1.5 seconds.
Other validation and builds ran concurrently, so timings are not controlled
startup benchmarks and RSS is not a universal upper bound. Earlier experiments
failed around 5.8–6.1 GiB. The final successful run does not establish stability
for arbitrary proof styles or longer sessions. These lessons improve teaching;
they do not claim a reduction in browser RAM use.

Complete replay of all 1,354 catalog levels, other browsers, Android device tests
and native-speaker review remain outside this validation.

## Local deliverables

- Signed APK: `/home/user/leanapp/build/lean-offline-0.9.1.apk`
- Desktop ZIP: `/home/user/leanapp/build/lean-offline-desktop-0.9.1.zip`
- Static browser preview: <http://localhost:8776/>

The APK signature and alignment were verified with the existing release key.
The desktop bundle contains its browser Lean engine and libraries; Python only
serves static files. Nothing was pushed or deployed. Artifact sizes, SHA-256
digests, source pins and detailed check summaries are in the
[machine-readable record](course-teaching-validation-2026-12-20.json).
