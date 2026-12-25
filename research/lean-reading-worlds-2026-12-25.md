# Lean Reader: from the basics to a software contract

This extends the
[first reading course](lean-reading-course-2026-12-24.md). The goal is that
someone who finished it can open a Lean contract for real software and say
who supplies what, what is promised, when, and what stays open.

## Arrangement

The published 48 lessons keep their texts, order and identifiers. They are
now the first world and the optional last one. Three worlds lie between:

| World | Lessons | Reading task |
| --- | ---: | --- |
| Lean basics | 44 | The published core course. |
| Read a specification | 28 | Find the whole claim, its scope and its suppliers. Read laws in records, six relations between lists, positions, and definitions by cases. |
| Systems that change and fail | 24 | Step relations, histories given by rules, windows, reachability, `Except` and `do`, contracts of calls that can fail, machine numbers, opaque functions and axiom reports. |
| Audit a contract | 9 | Follow one promise through several definitions, then read an unseen contract alone. |
| First proofs | 4 | The published optional chapter. |

There are 252 exercises: 131 questions about meaning, 49 choices of code,
27 completions and 45 sorting questions. The Inventory has 111 entries.

The last chapter is a message outbox. It has an opaque key function, a
fallible transport with a law that applies only to some answers, a history
given by rules and a byte counter with a guard. The theorem has two parts
that hold for every transport and one that needs an honest one. It promises
neither delivery nor progress. The hints of this chapter do not reveal
answers. The proof and a model reading open after the last question. The
application cannot grade the learner's own notes and says so.

## What changed in the reader

- Worlds group chapters on the home page. The order of lessons stays linear.
- A sorting question puts three to six lines into two or three groups. It is
  answered with buttons, so it needs no dragging, and it works with the
  keyboard. The stored answer has one digit per line in the authored order,
  independent of language and of the displayed order.
- Lessons can have a table, a closing reading and a proof that stays hidden
  until the last question is answered.
- `COURSE_REVISION` is 2. The storage key and the notebook format stay as
  they were. A bookmark in the middle of the published course keeps its place.
  Someone who finished it continues with `record-update`, the first new lesson.
  Tests replay notebooks of version 0.10.2 for these cases.
- An older version can read a new notebook but drops lessons it does not know.
  Keep a backup from the new version before going back.

## Lean and libraries

Lean is 4.36.0, revision `611c117bfaf7b7ae1cfcf246ce6fba31e8f509e9`. The
companion with all complete examples imports only `Std`. Three lessons show
the notation of other libraries, because contracts for Rust programs use it:

| Source | Revision | License | Used for |
| --- | --- | --- | --- |
| [Mathlib](https://github.com/leanprover-community/mathlib4) | `fc4f59e577fe`, as in `nix/sources.json` | Apache-2.0 | `Finset` counts, `Relation.ReflTransGen`, `List.Subperm` |
| [hax](https://github.com/cryspen/hax), `hax-lib/proof-libs/lean` | `9eb0656b8b37579cc6e76070ea0fdae854ef0c84` | Apache-2.0 | `CoreModels` |
| [Aeneas fork used by hax](https://github.com/pereq-dev/aeneas), `backends/lean` | `cfd79c8dfbf5c40cce1fb0bcf0cd0698ba648139` | Apache-2.0 | sized integers, `RustM`, arrays, `ControlFlow` |

All three use Lean 4.36.0 at these revisions, so nothing had to be ported.
No code of these projects is included in the application. The lessons contain
a few short expressions written for this course in their notation.
`nix-build reading/external.nix` compiles the libraries, then the expressions
and proofs of the answers. It is not part of the normal build.

The course does not teach separation logic, weakest preconditions, `mvcgen`,
coinduction or how to write longer proofs.

## Checks and review

- Lean 4.36.0 compiles the companion with 76 completed examples, prints 111
  Inventory entries and 7 proof states, and rejects 16 wrong variants.
  `reading/tests/Answers.lean` proves the claims behind answers that a
  program can decide.
- The expressions with Mathlib, hax and Aeneas compile against the revisions
  above without `sorry`. The first run corrected two descriptions of what Lean
  prints for a sized integer.
- In Chromium every lesson was opened and every question answered in English
  and Russian. In the other eight languages the test covers four lessons with
  all kinds of exercises. All ten languages passed at a width of 360 pixels.
- Notebooks of 0.10.2 keep their place, answers and notes. The import limit
  had to grow, because a notebook with long notes for all lessons no longer
  fitted.
- Codex and Astra 6.3 Ultra reviewed the course itself twice. The review changed
  among other things the explanation of `variable` and `include`, the reading
  of `R i j → S j` with implicit arguments, and hints that gave answers away.
- A third review by both compared a sample of the translations from all ten new
  chapters. It found wording that turned “there is one” into “there is only
  one” in Spanish, Italian and Portuguese, a misleading hint in all eight
  dictionaries, and several smaller points. All of them were applied.

Nobody has tested the new lessons with students or on a physical device, and
no native speaker has reviewed the translations.
