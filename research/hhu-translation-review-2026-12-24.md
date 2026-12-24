# Technical language review of the HHU additions

The source revisions and licenses are recorded in
[hhu-catalog-2026-12-24.md](hhu-catalog-2026-12-24.md). This review
concerns the additional translations in Lean Offline, particularly Real
Analysis. It is a technical review by Codex and Astra 6.3 Ultra, not an
independent native-speaker or classroom certification.

This note describes the catalogs of release 0.10.0. A later review found
many remaining errors in them and replaced most of these texts. See
[translation-review-2026-12-24.md](translation-review-2026-12-24.md).

## Material corrections

A late reading of the generated catalogs found domain errors that passed
placeholder checks. In the analysis course, “Const Times Limit” became a
time limit in several languages. Korean convergence was described as
composition, Chinese integrability as convergence, and integration as
generic combination. Some bare Lean declaration names were translated
into unrelated prose. The Russian opening confused calculus with a
calculation and the intermediate value theorem with monetary value.

Codex rewrote 64 existing messages in each of German, Spanish, French,
Italian, Korean, Brazilian Portuguese and Chinese: 448 translations.
Four further entries revise the opening dialogue in Spanish, French,
Italian and Brazilian Portuguese, making 452 corrected translations.
Twenty-six of its 38 paragraphs receive contextual revisions; all
speaker roles are restored, with all 48 code placeholders and original
illustration and link targets retained. Eleven further contextual edits
standardize the intermediate value theorem terminology in French,
Italian and Brazilian Portuguese, bringing this overlay to 463 entries.

The shorter messages include mathematical titles, tactic spellings and
foundational definitions. The definition review checks the roles of
functions, input points and limits; quantifier order for convergence and
Cauchy sequences; Riemann sums, integrals and integrability; partial
sums versus series; open sets and compact covers; upper bounds and
suprema. Placeholder multiplicities are preserved even where natural
word order changes.

Astra supplied 691 Russian revisions, including 549 directly drafted or
specifically edited passages, and 742 Ukrainian revisions, including 595
direct rewrites. The remaining revisions apply contextual terminology
and heading corrections. German (31), Korean (28) and Chinese (20)
overlays also rewrite the full opening and selected calculus and
intermediate-value passages. Counts describe submitted overlays and can
overlap other edits. The central merger applies these through the shared
content pipeline. The catalog report records the final packaged scope.
The mathematical source statements remain unchanged by these language
edits.

## Shared teaching corrections

Seven shared overrides correct source narration or restore damaged code
delimiters in all ten languages. The arbitrary-large-index exercise
excludes limits with absolute value below five. The finite-sum estimate
bounds a term’s absolute value by the sum of absolute values, using a
weak inequality. The arithmetic sum over `range N` uses `N * (N - 1) /
2`, rather than `N * (N + 1) / 2`. The finite-sum triangle inequality
regains a missing absolute-value bar. The antitone exercise regains its
closing backtick and explains nonincreasing sequences and the lower
bound needed for the Cauchy argument, including that equal successive
terms are allowed. These are prose and formatting corrections; the
corresponding Lean statements are retained. The real content finalizer
checked all 70 passage/language expansions.

The integral introduction also distinguishes the game’s model from the
full Riemann definition. `HasIntegral` checks convergence of
equal-width, right-endpoint Riemann sums. For arbitrary discontinuous
functions, this criterion is weaker than convergence for arbitrary
tagged partitions. The indicator of the rationals on `[0, 1]`
illustrates the difference: every sampled endpoint is rational, so each
sum with a nonempty partition equals one although the function is not
Riemann integrable in the usual sense. The all-ten-language passage
makes this limitation explicit, corrects the integration terminology and
retains all thirteen original code/math displays. No definition or
theorem is changed.

## Limits and future review

Real Analysis alone has roughly 466,000 translated characters in the
Russian catalog. This work does not constitute a sentence-by-sentence
rewrite of every long dialogue in all nine additional languages. The
corrected definitions and selected instructional prose improve the
course, but the remaining translated narration still needs independent
subject-aware language review.

Structural checks protect Lean code, math, placeholders, links and
markup. They cannot establish that prose conveys the right mathematics:
the input/output reversal and the monetary interpretation of “value” are
examples. Future reviews should inspect complete definitions and worked
examples, rather than treating a clean placeholder audit as
certification.
