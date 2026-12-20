# Game Theory

The course contains 83 exercises in 19 worlds. The original English lessons,
small examples, documentation and teaching models are part of Lean Offline
under the MIT license in [LICENSE](LICENSE). The build uses Lean 4.36.0 and
the exact dependency revisions in [lake-manifest.json](lake-manifest.json).
The source language is English. Translations are supplied by the shared
Lean Offline content pipeline.

## Mathematics reused in the course

[The EconCSLib contributors](https://github.com/gametheoryinlean/EconCSLib/tree/e4b6302a8b6743c9ba57597be67d85814fccc619/EconCSLib/GameTheory/StrategicGame)
provided the four modules in [Game/Economics](Game/Economics). The source
revision is `e4b6302a8b6743c9ba57597be67d85814fccc619`. The original filenames
are `Basic.lean`, `BestResponse.lean`, `Dominance.lean` and
`NashEquilibrium.lean`. We retained the copyright notices, marked the local
adaptations and relocated module imports. The mathematical declarations are
unchanged. These four files are under
[Apache 2.0](LICENSE.EconCSLib). See also [NOTICE.EconCSLib](NOTICE.EconCSLib).

[Game/Model.lean](Game/Model.lean) converts a two-player table to that
strategic-game representation. The theorem `GT.strategic_iff` proves the
equivalence of the two best-response conditions and the library's definition
of Nash equilibrium. In the dominance lessons the term weak dominance means
at least as good in every case. The lesson with a tie also checks a strict
gain in one case.

The mediated meeting game uses a finite joint probability distribution and
both players' obedience inequalities. A point-mass alias for pure Nash would
not establish that result. The worked examples and the real two-action
fixed-point argument were written separately for this course.

The organization draws on the topic sequences of
[MIT 14.12](https://ocw.mit.edu/courses/14-12-economic-applications-of-game-theory-fall-2025/pages/calendar/)
and [Yale ECON 159](https://oyc.yale.edu/economics/econ-159).
The observation and commitment exercises and the finite strategy bridge adapt the mathematical progression of
[Lean Odyssey](https://github.com/Anchen0823/lean-odyssey/tree/e9ae71766ab6884bcd565c1b4d111370f24825b9/Game/Levels/StrategyGames)
at revision `e9ae71766ab6884bcd565c1b4d111370f24825b9`, using the coin game
already developed in the course. We retained the upstream
[MIT notice](LICENSE.LeanOdyssey). The prompts and illustrations were
created for Lean Offline. The optional infinite-play exercises give
elementary examples of the games discussed in
[Sven Manthe’s Borel determinacy formalization](https://github.com/sven-manthe/A-formalization-of-Borel-determinacy-in-Lean/tree/42bc874b2357ca7e7573b31854a0d09761e11e41).
That library and the general Borel determinacy theorem are not imported.

## Scope of the proofs

- The matrix examples prove particular guarantees and optimality conditions
  by exact rational arithmetic. The saddle bounds certify the value of the
  stated game. They are not a proof of general minimax.
- Entry and bargaining use complete plans for the specific trees shown.
  The memory example illustrates why perfect recall matters. It does not
  attempt the general mixed and behavioral strategy equivalence theorem.
- The repeated game verifies one-period incentives under the stated
  continuation values. The Bayesian game uses equally likely buyer types
  and an independent equally likely product outcome. The signaling exercise
  uses a separating assessment and only beliefs concentrated on one type.
- The auction theorem covers a single bidder who wins ties and pays the
  highest rival bid, with quasilinear utility, no budget constraint and no
  externalities. Coalition and evolutionary examples use the stated finite
  models.
- The final world proves the implication from a fixed point of the specified
  adjustment to absence of profitable mixed deviations for two players with
  two actions each. The fixed-point theorem is explained as a separate
  mathematical input. No general Nash existence axiom is added.
- The two optional worlds prove a win/loss certificate for two successive
  Boolean moves, exhibit strategies for infinite games decided at a specific
  digit, and prove two payoff sets open. Full determinacy, its conflict
  with choice and the distinction from Borel determinacy are explained in
  prose. No determinacy axiom or assumption is added.

See [coursecoverage.json](coursecoverage.json) for the sequence and the
exact Lean goals. Its authored status records the presence of exercises.
The application's release checks track native and browser validation.
