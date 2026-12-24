# Learning to read Lean 4 before the games

## Scope and source pins

This is a first course for someone comfortable with elementary arithmetic
who has never used Lean. Its goal is independent reading of small Lean
definitions and theorem statements. It does not cover the full language,
elaboration, metaprogramming, or advanced proofs. The last chapter is an
optional introduction to reading proof states in the games.

The local reference was AnTT Reader 0.3.1 at
`/home/user/anttapp`, Git revision
`526bfbc1d316ee8de3968075584e1c158f8548439f25534f5dc121432a71bbf9`.
Its README, bilingual authoring helpers, generated course schema, and
browser interface informed the reading sequence. The application and
course there carry Apache-2.0 notices and preserve the initial MIT license.
The adapted interface and bundled font retain their own notices under
`/home/user/leanapp/reading/ui`. The English and Russian Lean lessons and
examples were written for Lean Offline. They use Lean syntax throughout.
In particular, propositional equality is `=`, conjunction is `∧`, and
`∃` expresses existence in `Prop`.

The source checkout started at Lean Offline revision
`e991029c815ba827f1d541b22a43da78527abf4b`. The compiler and standard
library are Lean 4.36.0, upstream revision
`611c117bfaf7b7ae1cfcf246ce6fba31e8f509e9`, Apache-2.0. The companion
imports only `Std`. There is no Mathlib or GameServer dependency. A future
Lean upgrade should check the printed proof states, axiom reports, error
diagnostics and spelling of conditional lemmas. The payment example uses
`ite_eq_left` and `ite_eq_right`, which supersede the deprecated names
`if_pos` and `if_neg` on this compiler.

## What the path teaches

There are 44 core lessons and four optional ones. Each begins with an
explanation and a reading excerpt. The 93 exercises include 48 questions
about meaning, 25 choices of code for a requested meaning, and 20 bounded
completions. Each has three progressively more specific hints. The
Inventory has 56 entries with their own examples.

| Part | Lessons | Reading task |
| --- | ---: | --- |
| Values and types | 5 | Distinguish a type query, a computation and a definition. Compare natural and integer subtraction. |
| Functions | 7 | Follow parameter order, grouping, partial application, anonymous functions and local names. |
| Claims | 6 | Separate a proposition from a Boolean test and a proof. Recognize theorem inputs and conclusions. |
| Logic | 7 | Interpret bounds, logical connectives and quantifiers. Track whether a witness can depend on an input. |
| Data | 6 | Trace list and optional-value patterns, including a recursive call on the tail. |
| Richer types | 6 | Read generic functions, implicit arguments, records, inductive alternatives, bounded numbers and type classes. |
| Context | 4 | Trace imports, namespaces, section parameters, opacity and global assumptions. |
| Project | 3 | Read a payment function, check its boundary and audit its two theorems together. |
| Optional proofs | 4 | Read a goal, introduce an input, follow two branches and rewrite by an equality. |

The project uses a simple wallet model with a natural-number balance. The success
theorem requires `cost ≤ w.credit`. An exact payment succeeds and returns
a wallet with zero credit. The rejection theorem needs the negated
comparison. Together they determine the result for every natural cost.
Neither theorem says anything about an external bank or a storage write.
An earlier lesson introduces a named axiom to show how hidden assumptions
can enter a proof. The native test checks that neither payment theorem
depends on it.

The course offers English and Russian source text through
`/home/user/leanapp/reading/course.py`. The shared localization build
also targets German, Spanish, French, Italian, Korean, Brazilian
Portuguese, Ukrainian and Chinese. Backtick-delimited Lean fragments,
raw source, answers and symbols stay fixed. The native examples below cover
the source code shared across languages. The separate localization checks
are described at the end of this note.

## Reproduce the content checks

Run the following with Python 3 and the pinned Lean executable. The
temporary output directory is optional.

```sh
python3 /home/user/leanapp/reading/tests/native.py \
  --lean /nix/store/psavqc9nbz7vgb8rrskj97h1013n7dl3-lean-toolchain-4.36.0/bin/lean \
  --out /tmp/lean-reader-native-review
python3 /home/user/leanapp/reading/build.py \
  --out /tmp/lean-reader-draft --languages en ru
```

The native check on 2026-12-24 passed with warnings treated as errors.
It compiled the complete generated companion and a second program with
one namespace per lesson. The second program disables automatic implicit
variables and includes only declared earlier dependencies. It checks all
45 completed code answers and all 56 Inventory examples, supplying local
context for abbreviated branches, binders and expressions. It compares
seven actual `trace_state` results with the expected displays, including
both branches of the conjunction and the remaining goal after the first
bullet. The extra lower-bound hypothesis in the displayed goal is an
intentional distractor. Only that example locally suppresses the
unused-variable lint.

A separate negative program produced eight required type errors at the
expected locations. They include a false equality, a Boolean in a number
position, a failed proof by reflexivity through an opaque name, a wrong
hypothesis, a fixed witness where a varying one is needed, and confusion
between absence and zero. Well-typed alternatives with a different meaning
are diagnosed by the reading exercises. Lean's type checker alone could
not reject all such alternatives.

For the shared Chromium preview, run the following while the static
preview server is serving the reader at the URL shown.

```sh
READER_URL=http://localhost:8783/reading/index.html \
  node /home/user/leanapp/reading/tests/mobile.mjs
```

The test writes its count, overflow and clipboard checks to
`/home/user/leanapp/build/reading/mobile/results.json` and saves
screenshots of the interval, proof branches and Inventory in that same
directory for English and Russian. During the full path traversal it uses
DOM events directly. The representative wrong answer, hint reveals and
clipboard checks use Playwright taps. English and Russian were
checked at a simulated 360 × 760 viewport. All 48 lessons and the 93
exercises in both languages fit without page-wide horizontal overflow
through the hint and feedback stages. A manual screenshot review covered
the interval table, a wrong answer with progressive hints, a two-column
proof lesson and a glossary dialog. Tapping Copy in both languages put the
exact goal excerpt on the clipboard, showed the translated confirmation
and restored the original label.

The reader grades bundled choices and short fragments locally. It does
not execute arbitrary Lean proofs. The native source checks and Chromium
preview above do not certify browser WebAssembly execution, packaged
Android behavior, long-session resource use or classroom outcomes.

## Localization checks

The ten-language build passed. The German, Spanish, French, Korean and
Simplified Chinese dictionaries were checked against all 1,041 English
source keys, including UI labels. Every dictionary retained the exact
multiset of inline code fragments per key and the original line breaks.
The shared build also checks that translated answer choices remain
distinct. Code answers stay in Lean. Grading and accepted text are
shared across languages.

The German dictionary started from the offline translation draft. The
complete draft received a contextual pass. One mistranslation had made
an inclusive disjunction appear to require both sides. Another called a
binder an adhesive. The revisions distinguish the truth of a proposition
from the type of its proof, keep implication directional, and distinguish
a witness chosen after an input from one fixed before all inputs. They
also preserve the failure of the success theorem's premise at prices
above the balance. The Copy action now says “Kopieren”.

The other four dictionaries in this review were written directly from
the English source in lesson order. A local indexing helper replaced
numbered entries with their original English keys and inserted protected
code from those keys. It also supplied the repeated final hints for the
25 code choices and 20 completions using the exact answer fragments.
The final dictionaries are the development inputs. No indexing helper,
translator or model is needed to build or use the course.

The review considered the meaning of the three choices together and
the explanation on each branch. It paid particular attention to the
difference between a value and its type, Boolean tests versus equality,
strict bounds, either versus both, the scope of negation, quantifier
order, zero versus absence, and the difference between a model result
and a real transaction. The reviews are by language models. Native
speaker and classroom review remain open.

German, Spanish and French each passed the 360 × 760 sweep, with all 93
questions, three hint reveals per question, a representative wrong
answer and exact clipboard checks. The reports are in
`/home/user/leanapp/build/reading/mobile-de/results.json`,
`/home/user/leanapp/build/reading/mobile-es/results.json` and
`/home/user/leanapp/build/reading/mobile-fr/results.json`. These sweeps
use a selected translation with English and Russian available. The
ten-language integration tests cover the combined menu separately.

## Offline Korean and Simplified Chinese fonts

A default Chromium profile on the test machine had DejaVu but no CJK
system fonts. Both syllables and Chinese characters rendered as empty
boxes. Installing Noto in a temporary test font configuration confirmed
the cause. Relying on a local font after the system stack still left
some navigation labels as boxes, even when the lesson title looked
correct. The two reader languages therefore put their own local
subsets first. These subsets contain no Latin characters. Lean code
continues to use DejaVu Sans Mono.

The upstream [Noto Sans CJK 2.004 release](https://github.com/notofonts/noto-cjk/releases/tag/Sans2.004)
is tagged at commit `523d033d6cb47f4a80c58a35753646f5c3608a78`.
The source collection is
`Sans/Variable/OTC/NotoSansCJK-VF.otf.ttc`, SHA-256
`d3d8256cdec8dbcb3552284bc6b20c734dd60c2ee9df83b5758e34807c4bac32`.
The complete SIL Open Font License 1.1 is retained at
`/home/user/leanapp/reading/ui/fonts/NOTO-OFL.txt`. Its SHA-256 is
`6a73f9541c2de74158c0e7cf6b0a58ef774f5a780bf191f2d7ec9cc53efe2bf2`.
The subsets keep the copyright and licensing records and have new family
names. Face 1 is Korean and face 2 is Simplified Chinese.

The optional font derivation reads the repository lockfile for nixpkgs
revision `5b31ff946309736077f0c4ee23bb85d0a0a1c181`. It used Python
3.13.18, fontTools 4.61.1 and Brotli 1.2.1. It produced the same bytes as
a check with Python 3.14.10 and fontTools 4.63.0. The ordinary application
build copies the committed fonts. It does not fetch the collection or
depend on fontTools.

| Subset | Code points | Bytes | SHA-256 |
| --- | ---: | ---: | --- |
| Lean Reader KR | 479 | 52,068 | `aa659b8177b738ed01fd8d7204ced80aa5c1c906192b4df2629073548180c91c` |
| Lean Reader SC | 648 | 158,204 | `087f06caf2cff051abb97e1b51bb8845561aef7f303cd7230cca0d134c74fc54` |

To regenerate from the checked-out sources, use the following commands.
The regular Python unit tests check that both output hashes still match
the recorded, decoded font character maps and that no new CJK characters
in the dictionaries or action labels are missing.

```sh
cd /home/user/leanapp
fonts=$(nix --extra-experimental-features 'nix-command flakes' build \
  -f /home/user/leanapp/reading/fonts.nix --no-link --print-out-paths)
install -m 0644 "$fonts/coverage.json" /home/user/leanapp/reading/coverage.json
install -m 0644 "$fonts/"*.woff2 /home/user/leanapp/reading/ui/fonts/
python3 -m unittest discover -s /home/user/leanapp/reading/tests -p '*_test.py'
```

The browser check used the final ten-language assets via a local static
HTTP server. No special font configuration was set. With this preview
already served, the commands were as follows.

```sh
export READER_URL=http://127.0.0.1:8841/index.html
node /home/user/leanapp/research/check_reader_fonts.mjs
READER_MOBILE_LANGUAGES=ko,zh \
  READER_MOBILE_REPORT=/home/user/leanapp/build/reading/font-review/mobile \
  node /home/user/leanapp/reading/tests/mobile.mjs
```

Chromium reported the two custom fonts for every one of the 478 Korean
and 647 Chinese characters that the decoded font maps had at that time. It also reported
them on lesson headings, body text, the selected language and all four
navigation labels. The code pane used the bundled monospace font. The
report and screenshots are under
`/home/user/leanapp/build/reading/font-review`. These subsets cover the
current reader text. Additional characters typed into free-form notes,
text in other games and other applications depend on platform fonts.

With those final bundled fonts, both Korean and Simplified Chinese
passed all 93 exercises at 360 × 760, including all three hints, the
representative wrong answer, the clipboard round trip and the restored
button label. The two runs had no page-wide horizontal overflow. The
combined report is
`/home/user/leanapp/build/reading/font-review/mobile/results.json`.
