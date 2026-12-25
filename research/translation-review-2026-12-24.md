# Review of the reader and the three HHU games

This review covers what commits `e176fe7` to `e932d3e` added: the Lean
Reader course, the Probability, Real Analysis and Verbose Lean games,
their translations and their documentation. Claude did it. Astra 6.3 Ultra
was not available in that session, so the project's usual second review of
the new translations is still open.

## English

- Probability: about 245 inventory entries and 34 level titles were
  telegraphic or puzzling, such as “Throwing a point mass is no throw.” and
  “Something out of nothing: no way.” Each entry was rewritten as a full
  sentence that says what its theorem states. No Lean statement, proof or
  hint changed.
- Reader: three questions and the explanation of `rw` were reworded. After
  rewriting, `rw` tries `rfl`.
- Verbose: overrides correct slips of the original text, for example
  “conjunctions” in the lesson on disjunctions, `b : A` for an element of
  `B`, and `fun f ↦ f x`.
- Real Analysis: 20 further overrides correct the original lectures. Among
  them: sequential compactness needs a closed set, the Archimedean property
  follows from completeness and is not equivalent to it, the matrix of the
  double series has the entries `1/2^(j-i)`, ten buses in Hilbert’s hotel
  need the rooms `R(11n)`, and the compactness proof for `[a, b]` speaks of
  the set `T`, not `S`.

## Translations

The catalogs of 0.10.0 were mostly NLLB-200 drafts. A sample showed wrong or
meaningless sentences in every language, so whole texts were replaced:

| Course | Work |
|---|---|
| Probability | all 572 texts translated anew in nine languages |
| Real Analysis | all 936 texts translated anew in de, es, fr, it, ko, pt-BR and zh |
| Real Analysis, ru and uk | every text compared with the English, about 330 rewritten |
| Verbose | the 281 texts it does not share with Reintroduction to Proofs compared with the English, about 200 to 255 rewritten per language |
| Reader | all 1,043 texts compared with the English in eight languages, few changes except in German, which now says “du” like the games |
| Reader, Russian | authored text proofread, about 20 corrections |

A glossary with one table for the nine languages fixed the terms for limits,
measures, sampling, circuits and Lean’s proof state. In the Verbose game the
words for “goal” follow the texts it shares with the original game.

## Checks and limits

`tools/i18n_tool.py check --complete` reports no errors for the 27
catalogs. Some warnings remain in Real Analysis. They come from corrected
sentences, such as one that no longer mentions ℚ. The content finalizer
applies every catalog and override. The Probability game was built from the
changed patch, and the reader’s native Lean, notebook and font tests pass.
The two CJK font subsets were regenerated for the new characters.

The texts were read, not tried in the app: no APK or web bundle was built
for this review, and no browser or Android check was made. No native speaker
has reviewed the translations.

## Follow-up

Codex and Astra subsequently checked these changes and corrected remaining
mathematical explanations. See the
[follow-up review](translation-followup-2026-12-25.md) for findings, checks
and review limits.
