# Verbose Lean and the series exercises in the HHU catalog

## Two ways to work through the same mathematics

Emily Riehl's [Verbose Reintroduction to Proofs](https://github.com/emilyriehl/VerboseReintroductionToProofs/tree/f2147dee31b151c68b98d41bcad3ba01c4ab04ac)
provides a separate exercise track through the same dependent type theory
and proof writing curriculum as [Reintroduction to Proofs](https://github.com/emilyriehl/ReintroductionToProofs/tree/cca2b5de08d5ac0f265e04013572605edec6cee4).
A learner can start with either one. Verbose Lean's sentences use controlled
English. For example, the identity function takes two steps.

```lean
Fix z : A
Let's use z
```

The [ported Verbose Lean dependency](https://github.com/emilyriehl/verbose-lean4/tree/9001404e85b2363e98c79f98447e4762e3a118fe)
comes from Emily Riehl's revision of Patrick Massot's Apache-2.0 project.
The game itself is MIT, with Jon Eugster credited for the template and
Emily Riehl for the course. Its license also identifies the adapted
syntax under Apache-2.0. The game supplies the blue jay and Curry–Howard
cover. Its selected PNG is 1,035 by 568 pixels.

Both games use Lean 4.36.0 at
`611c117bfaf7b7ae1cfcf246ce6fba31e8f509e9`, GameServer at
`8d7bd73afb67c560c277570e3f513a4a354a00e4` and Mathlib at
`fc4f59e577feb1a4956671bc04ac18aaaf8cd842`. The upstream comparison
script and a separate check of the imported level files agree on world
dependencies, level order, titles, hypotheses and conclusions. Of 159
source files, 158 are active in 17 worlds. Both copies leave the unused
boss level of Equivalence World out of the imports. The only changes to
the active, whitespace-normalized statement headers are four Boolean
levels (4, 6, 7 and 9) that explicitly qualify `Bool.and` or `Bool.or`.
Verbose Lean reserves the corresponding unqualified words.

## Loading Verbose Lean in WebAssembly

Chromium 159 ran out of stack while opening the first exercise, before
the learner entered a command. A bare identity problem succeeded with
`GameApi` alone and failed after importing `Verbose.English.All`.
The worker trace showed `Lean.finalizePersistentExtensions` calling
`Lean.mkStateFromImportedEntries` and repeated calls to
`Array.foldlMUnsafe.fold`.

Verbose stores its current configuration in a single-value extension.
Its original import callback started with the default value and
replaced it at each registration in module order. The
[package patch](../content/patches/VerboseReintroductionToProofs/wasm-single-value.patch)
searches from the end for the last nonempty module and takes its last
registration. If all modules are empty, it returns the default. This
avoids the deep fold while leaving every level and tactic unchanged.

[The equivalence proof](SingleValEquivalence.lean) covers arbitrary
arrays of registration arrays. Induction on the number of modules
separates the empty final module from a module with a last registration.
The second theorem specializes the result to the actual Lean import
monad. Lean 4.36.0 checked the file. The axiom report for
`verbose_single_value_import_eq` listed only `propext`,
`Classical.choice` and `Quot.sound`.

To isolate this change, the browser test replaced just the compiled
single-value extension in a private copy of the packaged library. The
other 34 Verbose modules, the course and the web engine were unchanged.
The first level then showed a goal for an empty submission, rejected
an unknown name, accepted the reference and passed a revisit. A fresh
Chromium profile completed the first exercise, the identity function
using `z`, and all 15 commands in the final dependent-functions
exercise. It restored the saved opening hint on revisit. The request
recorder observed all workers and reported no external requests.

## Native checks and teaching review

The game provides a plain-text version of `help`. The offline patch
removes the import whose only effect was to make the testing axiom
available through `xyzzy`. The packed import closure does not contain the
test module. The native API rejected `xyzzy`, offered `Let's use a` on
`help`, and accepted `Let's use an assumption` in the first exercise. A
trailing period caused a syntax error. We removed the upstream claim that
the game automatically drops a period before sending the line to Lean.

The native replay used the locally packed course, the level inventory and
the authored solutions. An empty submission left goals on all 158 levels.
On every level, `exact lean_offline_missing_name` produced an error, and
the reference proof completed. The first reference completed again after
the run. The later changes to hints, prose and inventory labels left
these proofs intact. This check ran under concurrent build load, making
the timings unsuitable for estimating device speed.

In Natural Numbers World, the inventory label `add_zero` originally
resolved to the more general Mathlib theorem. The level unlocks the
natural-number version. A native trial rejected `We conclude by add_zero n`
and accepted `We conclude by Nat.add_zero n`. The inventory and examples
now use the qualified form. The rebuilt inventory passed the semantic
audit. We also corrected the description of the successor case in the
recursive definition of addition.

The native partial-proof checks included the following states.

- In Function World 1, the optional hint after `Fix z : A` uses the name
  `z` in `Let's use z`. That command completed the goal.
- In Function World 6, `Fix y : B` followed by `We apply f` opens two
  goals. The visible hint explains their order. After `Let's use a`, the
  optional hint uses `Let's use y` for the remaining goal. This exercises
  a repaired interpolation where upstream always displayed `b`.
- In Implication World 2, `We apply h` changes the goal from `Q` to `P`.
  A visible prompt asks how to finish. The optional hint suggests
  `We conclude by p`, which completed the exercise.

The final Nix pack supplied four regression paths with 25 submitted
commands. [The native checker](check_verbose_hints.py) exports the real
states for the browser tests. It exercises both function examples, both
branches of the first conjunction and the final equivalence between a
dependent function returning pairs and a pair of dependent functions.

Forty-one levels have no explicit `Hint` command. Several short tasks
already explain the relevant case split or construction in the opening
text. The `help` command returned suggestions in 31 of 43 selected
states across ten longer tasks. In the other 12 it had no suggestion.
For example, in the last exercise it can suggest building the
equivalence componentwise but does not identify the projection needed
after fixing the argument of the first component.

The shared [text overrides](../content/i18n/emilyriehl/VerboseReintroductionToProofs/app-overrides.json)
add strategic guidance in 13 longer exercises, correct five references
to older hint and editing controls and fix the final introduction's
family type to `C : (x : A) → B x → Type`. The statement already had
that type. A scoped run of the content finalizer verified all 17
passages in ten languages. Their expanded code spans agree across
languages. Rendering the native hint records with each of the nine
translations preserved the commands in both conjunction branches and
the learner's names `z` and `y` in the function examples.

The generated English template has 949 entries. The companion course
already had translations for 668 identical source messages and the
passage about adding a successor. Two Russian passages needed placeholder
fixes. All nine translated catalogs pass the entry checks for the 949
messages. The new catalogs also reuse matching paragraphs whose inline
code slots can be aligned. They retain English
commands in every locale, since the parser requires those exact words.
The same applies to the native `help` suggestions. The prose work combines
existing translations, local NLLB-200 drafts and direct editing. The model
was [JustFrederik's CTranslate2 int8 conversion](https://huggingface.co/JustFrederik/nllb-200-distilled-600M-ct2-int8/tree/302d78f00e6fdb50a1064059df7c392b735e9d05)
of NLLB-200 distilled 600M. It is used only during preparation.

## Real analysis proof review

The companion review used Alex Kontorovich's [Real Analysis Game](https://github.com/AlexKontorovich/RealAnalysisGame/tree/ec73ebcb9fb08c8e6dfe9ee9db01aaf4802690c4).
The proof of Lecture 19 level 4 adapts [the ATLAS argument](https://github.com/Deicyde/atlas-lean/blob/035e1808ca0c8983682b74153a02628d616d77ce/MathlibExt/Analysis/Series/RiemannRearrangement.lean)
by Meta Platforms, Inc. and affiliates, under [Apache-2.0](https://github.com/Deicyde/atlas-lean/blob/035e1808ca0c8983682b74153a02628d616d77ce/LICENSE).
That source targets Lean 4.35. The port retains its notice and uses the
argument for mathematical instruction.

The game defines series convergence with the sequence of ordered partial
sums. Replacing this definition by unconditional summability would
destroy the problem. We proved the equivalence between the game's
epsilon definition of sequence limits and convergence at infinity in
the real metric. For absolute values, unconditional summability implies
convergence of the ordered sums, which is the direction needed in the
contrapositive argument.

The learner starts with an arbitrary target and uses the null-sequence
test. Conditional convergence forces the nonnegative and negative parts
to diverge in opposite directions. The construction reads the next
unused nonnegative term, including zeros, when the partial sum is at or
below the target and the next unused negative term otherwise. Repeated
crossings exhaust both queues in order. The crossing errors tend to zero
because the terms do. The exercise asks the learner for the ordering,
its bijectivity and its limit as separate steps. The reference theorem
still quantifies over every real target and supplies a genuine
permutation. A standalone Lean check against the game definitions
reported only `propext`, `Classical.choice` and `Quot.sound`.

Other checked proof repairs include passing between positive rational
and real tolerances, proving real Cauchy convergence by completeness,
bounding interval sums and alternating tails, and proving continuity
and differentiability of the cube by explicit local estimates. For the
cube, the neighborhood bound controls the quadratic factor after
factoring a difference. The student still has to choose a radius that
enforces the bound and the requested accuracy together.

The packed native API received 58 probes covering Lecture 19 level 4
and problem sets 18 (levels 6 and 7) and 22 (levels 2 and 3). They
included empty and incorrect submissions, each successive prefix of a
renamed solution and a return to the rearrangement theorem. The five
solutions and the revisit succeeded. At intermediate states the API
supplied the names chosen in the proof. Examples include
`GreedyCovers parts target`, `GreedyLimit parts nullTerms` and
`SmallProduct hfactor triangle`.
Earlier guidance can remain applicable after a `have` that adds a fact
without changing the target. In those states the API sometimes returned
the earlier hint as well as the next one.

These source and native checks do not establish usability in a browser
or on an Android device. Language review here is technical and selective.
No independent native-speaker review is claimed.
