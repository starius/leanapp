# Lean Reader

A reading-first introduction to Lean 4, placed above the games in Lean Offline.
It follows the explanation/example/question style of AnTT Reader, with a separate
notebook and a course written for Lean. No prior Lean knowledge is assumed.

The path has five worlds with 105 core and four optional lessons, 111 glossary
entries and 252 exercises: 131 interpretation choices, 49 code choices, 27 short
completions and 45 sorting questions. Every question has three hints, and
incorrect answers have their own explanations.

1. **Lean basics** (44 lessons): values and types, definitions, functions,
   propositions, quantifiers, lists, recursion, structures, indexed types,
   instances, namespaces and assumptions. A small wallet brings them together.
2. **Read a specification** (28): the parts and scope of a claim, laws inside
   records, membership, positions and order in lists, definitions by cases.
3. **Systems that change and fail** (24): step relations, histories given by
   rules, windows, reachability, `Except` and `do`, contracts of fallible calls,
   machine numbers, opaque functions and axiom reports.
4. **Audit a contract** (9): one theorem across several definitions, a method for
   unfamiliar contracts, and an unseen message outbox. Its hints do not reveal
   the answers. The proof and a model reading open after the last question.
5. **First proofs** (4, optional): goal displays, `intro`, separate goals and
   rewriting.

This is an introduction to reading Lean. It does not cover all Lean features or
arbitrary libraries. Three lessons show notation of Mathlib, hax and Aeneas;
the rest needs only `Std`.

The first world keeps the lessons, questions and identifiers of the published
course. `tests/published-0.10.2.json` lists them, because notebooks refer to
them. Someone who finished the earlier course continues with `record-update`.

Answers are graded locally from bundled choices and explicit accepted fragments.
Whitespace at the ends and repeated horizontal spaces are normalized. Other
mathematically equivalent expressions are not inferred. The proof games and
console provide live Lean checking.

## Shared build

`course.py` authors the first and the last world in English and Russian together.
`specifications.py`, `systems.py` and `audits.py` hold worlds two to four, and
`authoring.py` the helpers they share. `ui.json` supplies interface text; the remaining locale dictionaries live in `locales/`. `build.py` checks
identities, glossary references, answer choices and protected code, then creates
one static reader directory. Both client variants include that directory, so
the Android and desktop course content is identical. The normal build does not
translate text, download fonts or load a model.

```
nix build .#reading
```

The Nix build runs the native Lean companion, isolated examples, expected
rejections and notebook tests. `tests/Answers.lean` proves the statements that
sorting questions grade as true, false, possible or impossible. The excerpts for
other libraries need a separate developer check, `nix-build reading/external.nix`.
It compiles hax's `CoreModels` and Aeneas, which takes a while. For development, an English/Russian preview is:

```
python3 reading/build.py --out build/reading/preview --languages en ru
LEAN_READER_DIST=build/reading/preview node --test reading/tests/*.test.mjs
python3 reading/tests/native.py --lean /path/to/lean-4.36.0
```

`tests/browser.mjs` checks wrong and correct answers, every hint, tables, sorting,
the closing readings, Inventory, notes, persistence and desktop/mobile layout. By
default all questions are exercised in English and Russian, and a few lessons
with the real pointer in every language. The parts run side by side;
`READER_WORKERS`, `READER_LANGUAGES` and `READER_FULL_LANGUAGES` change that. The
independent mobile-layout sweep is in `tests/mobile.mjs`.

Run `BUNDLE_URL=http://localhost:8784/ node reading/tests/integration.mjs`
against a static desktop bundle. A URL prefix is supported and must end in
`/`. This checks catalog placement, the language round trip, browser
clipboard, export and import, and preservation of game progress.
`READER_URL=http://localhost:8784/reading/index.html node reading/tests/bridge.mjs`
uses Chromium with the actual injected Android bridge script. It simulates the
activity's messages, including results delivered before the reader is ready.
It does not test WebView or Android's clipboard and document providers.

## Languages and provenance

The source course and interface are authored in English and Russian, with
technical review by Codex and Astra 6.3 Ultra. The other eight languages are
contextually authored or revised by the same models. A local NLLB draft was
used when starting German; its wording was then reviewed and rewritten.
The final build consumes checked dictionaries and preserves literal Lean code.
See `locales/README.md` for provenance and review limits. These checks do not
constitute independent native-speaker or classroom review.

The interface is adapted from AnTT Reader revision
`526bfbc1d316ee8de3968075584e1c158f8548439f25534f5dc121432a71bbf9`.
Its Apache 2.0 and original MIT licenses and the DejaVu font notice are retained
in `ui/`. The AnTT/Rattle lessons are not included. See `ui/NOTICES.txt`.
Korean and Chinese also include small local Noto CJK font subsets, with OFL
notices. Their pinned developer regeneration target is `fonts.nix`; a normal
build uses the committed files and checks their character coverage.

The reader's notebook uses `lean-reader-v1`, separate from game progress and AnTT
Reader data. Exports have the `lean-reader` format. They preserve notes, answered
questions, hint use, review dates and the study bookmark. Imports merge rather
than replacing existing notes or revoking earned completions.
