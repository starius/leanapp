# Reader translation provenance

The course and interface are authored together in English and Russian in
`../course.py`, `../specifications.py`, `../systems.py`, `../audits.py` and
`../ui.json`. All eight additional dictionaries map the
same English source strings to translations. Lean snippets and inline code
are preserved literally; names are not translated inside code.

German started from the local NLLB developer pipeline. Astra 6.3 Ultra then
reviewed its complete dictionary against the course context and rewrote
misleading terminology, including binders, claims and proof assumptions.
Spanish, French, Korean, Ukrainian and Simplified Chinese were written
directly from the course context by Astra 6.3 Ultra. Italian and Brazilian
Portuguese were written directly by Codex. Russian and the reader's
mathematical explanations received a separate Astra review. Short interface
actions have explicit contextual translations in `../ui.json`.

Claude later compared all eight dictionaries with the English, corrected
unnatural or inconsistent wording and changed the German forms of address
from “Sie” to the “du” that the games use.

The three worlds added in 0.11.0 were translated by Claude, one agent for
each language. Each worked from the English and Russian texts in lesson order
with the existing dictionary for the terms, then read the result again in its
own language only. Their remarks about unclear or differing source texts were
applied to the English and Russian. Codex and Astra 6.3 Ultra reviewed the
sources and the translations; see
[the research note](../../research/lean-reading-worlds-2026-12-25.md).

The build fails on missing text or changed inline Lean code. It checks that
multiple-choice answers remain distinct and that all lessons have three
hints. Browser tests exercise answer grading, hints and rendered layouts.
The source examples, code completions, glossary examples and displayed proof
states have separate native Lean checks.

This is model-assisted authorship and review. It is not independent
native-speaker certification, classroom testing or a claim that structural
checks establish translation quality. The local translation model is a
developer tool and is not part of either offline application.
