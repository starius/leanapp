# Probability game port review, 24 December 2026

## Scope and inputs

This review compares the authored Lean Offline adaptation with the
completed statements in Peter Pfaffelhuber’s original course. The source
pins are as follows.

| Input | Revision | License |
| --- | --- | --- |
| pfaffelh/probability-game | `a2d7427fa50479c4537e157672bdca14cf921034` | Apache-2.0 |
| pfaffelh/journal, selected material from RandDoUnbundled | `24383aa87db95880373c5aec17ae5b270395146c` | Apache-2.0 |
| Lean 4.36.0 | `611c117bfaf7b7ae1cfcf246ce6fba31e8f509e9` | Apache-2.0 |
| Mathlib | `fc4f59e577feb1a4956671bc04ac18aaaf8cd842` | Apache-2.0 |
| hhu-adam/GameServer | `8d7bd73afb67c560c277570e3f513a4a354a00e4` | GPL-3.0 |

The adaptation is in
`/home/user/leanapp/content/patches/probability-game/offline-game.patch`.
The original interface teaches in English and German. This audit reads
the adapted English mathematics and uses the native English proof API.
It does not certify localization, graphics, browser WebAssembly, Android
or classroom learning.

The progression has eight worlds and 121 levels. The 18 circuit tasks
and two additional distribution boards now have worked examples or truth
tables followed by Lean proofs. The four quizzes now ask for a prediction
and a proof of the conjunction of the matching statements. The visible
target can give away that prediction. There is no independent assessment
of a student's board construction or multiple-choice selection. The
offline exercises test the proof. The original draggable boards and
separate symbolic board checker are outside this port.

## Mathematical checks

The upstream test parser expands the intended choices in the original
gaps. All 117 non-quiz statements match those expansions exactly. The
four quizzes have 21 candidate statements. Running their prescribed
tactics individually in Lean succeeded on precisely the ten advertised
answers. A statement can be true and still fail a particular tactic.
For example the Bool quiz about commutativity needs more information than
splitting on just one input.

All 121 reference proofs were reconstructed as named theorems importing
only the port's proved rules. Lean reported no dependencies on unproved
game facts or placeholders. Fourteen proofs used no axioms, one used
only `propext`, and the other 106 used only `propext`, `Classical.choice`
and `Quot.sound`. Two lint messages on the same tactic sequence recommend
a simpler separator. The GameServer build also warns that no world
introduces the Boolean constructors as inventory items. The opening
world teaches both constructors directly.

The review checked the following distinctions against the definitions.

- The masses at the two Boolean singletons determine a measure. Their sum
  is one only with normalization. Recovering the other mass and comparing
  probability measures at one point use that assumption.
- `Ber p` weights the point masses at true and false by the probability
  and its complement. `do_draw` weights each branch by the probability of
  reaching it. A continuation can depend on the first draw. Repeating
  the same Bernoulli law without such dependence models independent draws.
- The majority example can be grouped by the first two successes or by
  the total number of successes. The two expressions
  `p² + 2p²(1-p)` and `3p²(1-p) + p³` agree. The explanation now connects
  the first grouping used in Lean to the second grouping in the example.
- The uniform law on a finite set scales counting measure by the
  reciprocal of its size. For the empty set the resulting measure is
  zero. It cannot be read as a probability law.
- The urn contains distinct labelled balls. An ordered sample removes
  each selected label. The final statistic counts labels of one colour.
  The cardinality proof counts ordered samples first, then cancels the
  common factorial. For a probability interpretation the number of
  draws must be at most the population. Too many draws give the zero
  measure even though the equality still typechecks in extended
  nonnegative arithmetic.

Lean proved all 20 concrete Boolean truth-table rows by reflexivity.
Separately, exact rational sums over paths checked the coin narratives
on a five-point grid including zero and one. Enumeration of distinct
ordered labels checked 180 success-count probabilities with both colour
counts between zero and three, including zero draws. These finite checks
test the examples. The Lean proofs supply the general statements.

## Teaching and hint checks

Review caught several issues beyond reference replay. The revised
Boolean tables place expressions containing vertical bars outside the
Markdown header. The early sum level explains the natural-number type and
finite summation. The first bind example now leads to a statement about
an arbitrary starting measure. The two-stage and three-stage examples
specify the relevant toss probabilities. The finite-set and list material
introduces its notation with concrete examples.

On the initial native pack all 427 steps in the 121 authored proof paths
had a visible hint and a hidden suggestion matching the next tactic.
There were 101 states with several simultaneous goals. Following the
canonical proof alone concealed eight failures with learner-chosen names.

| Level | Partial proof change | Hint that needed the student's name |
| --- | --- | --- |
| Discrete 6 | Introduce the singleton using `ext value` | Split on `value` |
| Binomial 5 | Rename the predecessor to `steps` | Use `steps` in both successor rewrites |
| Binomial 9 | Name the head `item` | Split on `item` |
| Hypergeometric 10 | Extract a label as `item` | Apply the erase lemma to `item` |
| Hypergeometric 13 | Call the tail proof `rest` | Specialize the induction hypothesis to `rest` |
| Hypergeometric 15 | Call the extracted proof `valid` | Derive absence of repetitions from `valid` |
| Hypergeometric 19 | Name the colour `colour` | Split on `colour` |
| Hypergeometric 20 | Name the inequality `distinct` | Supply `distinct` to the disjointness rule |

All eight prefixes were accepted before the hint edits. Each proposed
corrected next tactic was also accepted by Lean. The fixes use matched
names from GameServer instead of assuming the reference author's choice.
On the rebuilt level metadata each of the eight hints matched a separate
partial submission and Lean accepted every suggested next step. All 121
canonical paths passed again with no mismatch in the 427 states. The
sweep checks the first active goal, so later branches are inspected as
they become active. It does not cover all possible alternative proofs.

The rebuild reused the earlier native libraries. The translated game
texts and final package have separate checks. A broken-pipe warning was
logged when the native host closed after the full session. The check
returned success and saved every expected result. The last inventory
wording changes were checked in source only. They clarify the common
success probability in the binomial sum, the scale and nonempty-set
condition for uniform distributions and ordered sampling in the urn.

The recorded post-fix results and renamed prefixes are in
`/home/user/leanapp/research/probability-port-validation-2026-12-24.json`.

## Reproduction

Use a patched and built source checkout, the corresponding packed tree
and its matching native Lean host. On this review machine the commands
were run from `/home/user/leanapp`.

```sh
export PATH=/nix/store/psavqc9nbz7vgb8rrskj97h1013n7dl3-lean-toolchain-4.36.0/bin:$PATH
python3 /home/user/leanapp/research/check_probability_port.py \
  --source /home/user/leanapp/build/hhu/probability \
  --content /home/user/leanapp/build/hhu/prob-packed \
  --lean /home/user/leanapp/build/web-lean-host/bin/lean \
  --output /home/user/leanapp/build/hhu/prob-review.json
```

Omit either source or content to run only one part. Add `--variants-only`
to limit the API part to the renamed examples. The separate standard
catalog replay report at `/home/user/leanapp/build/hhu/replay-prob.json`
recorded all 121 reference successes, 121 checks of empty and invalid
attempts and a successful first-level revisit on the initial pack.
