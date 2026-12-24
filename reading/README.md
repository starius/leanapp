# Lean Reader

A reading-first introduction to Lean 4, placed above the games in Lean Offline.
It follows the explanation/example/question style of AnTT Reader, with a separate
notebook and a course written for Lean. No prior Lean knowledge is assumed.

The path contains 44 core lessons and four optional proof-reading lessons,
56 glossary entries and 93 exercises: 48 interpretation choices, 25 code choices
and 20 short completions. Every question has three progressively more specific
hints. Incorrect choices have their own explanations. The small wallet example
at the end brings together definitions, assumptions and guarantees.

The course covers values and types, definitions, application, parameters and
implicit arguments, functions, propositions, quantifiers, connectives, lists,
pattern matching, recursion, structures, inductive alternatives, indexed types,
instances, namespaces and assumptions. Optional lessons read goal displays,
`intro`, separate goals and rewriting. This is an introduction to reading the
language; it does not claim to cover all Lean features or arbitrary libraries.

Answers are graded locally from bundled choices and explicit accepted fragments.
Whitespace at the ends and repeated horizontal spaces are normalized. Other
mathematically equivalent expressions are not inferred. The proof games and
console provide live Lean checking.

## Shared build

`course.py` authors English and Russian together. `ui.json` supplies interface
text; the remaining locale dictionaries live in `locales/`. `build.py` checks
identities, glossary references, answer choices and protected code, then creates
one static reader directory. Both client variants include that directory, so
the Android and desktop course content is identical. The normal build does not
translate text, download fonts or load a model.

```
nix build .#reading
```

The Nix build runs the native Lean companion, isolated examples, expected
rejections and notebook tests. For development, an English/Russian preview is:

```
python3 reading/build.py --out build/reading/preview --languages en ru
LEAN_READER_DIST=build/reading/preview node --test reading/tests/*.test.mjs
python3 reading/tests/native.py --lean /path/to/lean-4.36.0
```

`tests/browser.mjs` checks real clicks, wrong and correct answers, every hint,
Inventory, notes, persistence and desktop/mobile layout. By default all questions
are exercised in English and Russian; the other languages get representative
reading/completion checks. `READER_FULL_LANGUAGES` changes that scope. The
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
