# Follow-up review of Claude's translation corrections

Reviewed commits `adf9b45`, `f4f760d`, `4db3c24` and `46fa16f` after
`e932d3e`, with Astra 6.3 Ultra as required by the project rules. Claude's
[review](translation-review-2026-12-24.md) is the baseline, not a claim
that the follow-up findings below were already resolved.

## Assessment and corrections

The rewrites improve clarity and subject terminology. The following
remaining issues were corrected through shared, ten-language overrides:

- Probability's `card_isLeft_mem_cons` counts distinct balls and requires
  the added ball not already to occur in the urn. Its description omitted
  that assumption. The corrected text retains the original five code
  substitutions and explains freshness.
- Probability's `prob_iff` uses a finite outcome space with measurable
  singleton events. The explanation now states this assumption rather
  than implying that arbitrary finite measurable spaces suffice.
- The analysis conclusion after the bounded-sequence theorem now states
  the Cauchy-subsequence result actually proved. Completeness of the real
  numbers gives convergence; closedness is needed to retain that limit
  inside the original set. Bounded sets alone are not sequentially compact.
- The interval-cover dialogue now keeps its extension inside the interval
  and explains why the supremum endpoint itself has a finite cover.
  A supremum equal to the endpoint alone does not prove membership.
- The Heine–Cantor discussion treats interval compactness independently
  from the function's continuity and retains the lecture's hypotheses.
- Obsolete `TermLtSum` references are replaced by `TermLeSum`. Displayed
  sequence and series definitions use `ℕ`, not an undeclared `N`.

No additional change to the Verbose translations was required. The reader
changes preserve every nonlocalized field: lesson and term identities,
order, code, graded answer indices and accepted fragments.

After release 0.10.1 the two Probability corrections were moved from the
overrides into the English text of
`content/patches/probability-game/offline-game.patch` and into the nine
catalogs. Overrides remain for mistakes in upstream texts.

## Verification and scope

Probability's changed patch contains exactly 245 inventory descriptions
and 34 titles. All 121 statements, reference proofs, hints and other
level data match the preceding release. All nine 572-entry catalogs passed
placeholder and table structure checks. Targeted contextual checks cover
bounds, complements, XOR, equal success probabilities, ordered sampling,
products, cancellation and falling factorials. The real finalizer applied
all twenty follow-up variants with the correct code substitutions.

The analysis and Verbose review checked 936 and 949 raw messages per
translated catalog for protected code, placeholders and links. The final
29 analysis override passages and 23 Verbose passages were rendered in all
ten languages using the client's Markdown/GFM/math/KaTeX dependencies.
There were no inconsistent code/math ASTs, orphan delimiters or KaTeX
errors. The prose review was targeted and contextual, not a full
native-speaker certification of every long translated passage.

Reader checks matched all eight dictionaries to the 1,043 source keys,
including duplicate-key and inline-code checks. Native Lean 4.36.0 checked
the companion, 48 lessons, 45 completions, 56 inventory examples, seven
proof states and eight intended rejections. A focused probe confirmed
`rw` tries reflexivity and checked forward/reverse rewriting and its
transparency limit. Four Python and four JavaScript tests passed.

Pinned font regeneration reproduced both CJK subsets and the coverage
manifest exactly, retaining the OFL notices. Chromium checked 479 Korean
and 648 Chinese glyphs. A fresh narrow-viewport run passed all 930 graded
question/language combinations, all three hints, incorrect-answer feedback,
copying and copied-label restoration without overflow or raw delimiters.

These checks justify building the corrected release. Packaging and signing
are recorded separately. They do not establish Android-device behavior or
independent native-speaker/classroom review.
