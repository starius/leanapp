# Proposed domain courses: strategy, cryptography, biology and Bitcoin

Planning date: 2026-12-20. Prepared by Codex with three Astra 6.3 Ultra research/review agents. This is a proposal, not an implementation or a release certification. Research used pinned source inspection and primary documentation; none of the newly shortlisted projects was built or replayed for this plan. The existing 0.8.0 courses retain their separate validation record.

The [candidate ledger](domain-course-candidates-2026-12-20.json) records source revisions, toolchains, licenses, intended reuse and unresolved gates. A matching Lean version is useful evidence, not evidence that a library works in our Android/browser interpreter.

Implementation follow-up: the [0.9.0 report](game-theory-bitcoin-implementation-2026-12-20.md)
records the authored Game Theory and selected Bitcoin consensus courses,
including two determinacy bridge worlds. The advanced foundations course and
the other subject courses remain proposals. The original planning text below
is retained as the record of the research and its boundaries.

## Recommendation

Create **four distinct courses**, with an eventual fifth advanced foundations course. Reuse mathematical libraries and selected existing lessons, then write our own progression, hints, exercises and small examples. No discovered ready-made game covers an entire requested curriculum.

| Course | Best starting point | How much authoring remains? | First deliverable after a separate implementation decision |
|---|---|---|---|
| Game Theory | Selected EconCSLib and MathEconLib modules; existing Microeconomics as a prerequisite; nine Lean Odyssey strategy lessons as an optional bridge | Most of the instructional game, plus missing or unsuitable definitions and examples | A compact normal-form/dominance/Nash pilot, then mixed strategies and sequential games |
| Cryptography: Security Games and Proofs | Our already-pinned CSLib, followed by VCVio's matching 4.36 release | Nearly all teaching material; oracle/probability infrastructure can be reused | Finite probability, correctness, perfect secrecy and a typed-oracle exercise |
| Bioinformatics | lean-biology for a light sequence foundation; alignment proof donors; PhyloLean for later phylogenetics | A new game around reusable formal components | DNA, reverse complement, distances and a small global-alignment specification |
| Bitcoin Consensus | Selective modules from Roasbeef/btclean; btc-verified for provenance and smaller component designs | A new teaching game; considerable specification/version mapping and boundary work | Bytes, CompactSize, transaction serialization, then a small Script interpreter world |
| Choice, Games and Analysis | Existing set-theory lessons, Mathlib ingredients, Manthe's Borel-determinacy development and a separate object-level foundations framework | A substantial advanced game; the AD branch needs more foundational infrastructure | Two optional finite/infinite-game bridge worlds first; full foundations course later |

Start with **Game Theory** as the strongest complete-course opportunity, then **Bitcoin** as the strongest protocol-correctness opportunity. DNA foundations and finite-probability cryptography are attractive small pilots alongside this roadmap, not commitments to develop four full courses simultaneously. Do not import all of Lean Odyssey or every library's aggregate module just to obtain a few definitions.

## Existing material and what it actually supplies

EconCSLib's inspected revision targets Lean 4.36 and the same Mathlib revision as our app. It supplies useful strategic-game, best-response, mixed-strategy and finite-tree infrastructure. MathEconLib is another matching-version source, particularly for Bayesian and distributional correlated-equilibrium material. These are library donors, not GameServer courses. [EconCSLib source](https://github.com/gametheoryinlean/EconCSLib/tree/e4b6302a8b6743c9ba57597be67d85814fccc619), [MathEconLib source](https://github.com/matheconlib/matheconlib/tree/2a850a8a6c7fbdb2a74020f509354ccf47772715).

Reuse must follow the actual definitions. EconCSLib's `IsDegenerateCorrelatedEq` is explicitly just the Nash condition for a point mass; its equivalence proof is `Iff.rfl`. It does **not** supply the general distributional lesson proposed below. Its Prisoner's Dilemma theorem named `pd_pareto_suboptimal` compares player 0 only; our lesson must establish the intended welfare comparison for both players. Inspect the precise dominance convention and use a subgame-perfect predicate tied to the particular tree. These are specification/teaching boundaries, not claims that the library's narrower theorems are false. [Correlated-equilibrium definition](https://github.com/gametheoryinlean/EconCSLib/blob/e4b6302a8b6743c9ba57597be67d85814fccc619/EconCSLib/GameTheory/StrategicGame/CorrelatedEq.lean), [example](https://github.com/gametheoryinlean/EconCSLib/blob/e4b6302a8b6743c9ba57597be67d85814fccc619/EconCSLib/Examples/PrisonersDilemma.lean).

The Chinese Lean Odyssey has nine strategy lessons, useful for existential choices, contingent responses and short Boolean games. They are not a substitute for university equilibrium theory. Its prerequisite chain and its different GameServer pin need an explicit bridge; localizing the whole 520-level course is a separate decision. Our integrated Microeconomics already covers preferences, finite choice and utility, not Nash equilibrium. [Prior source review](new-games-astra-review-2026-12-20.md), [Microeconomics integration](physics-semantics-microeconomics-2026-12-20.md).

CSLib's existing app pin contains perfect-secrecy/one-time-pad material, PRG interfaces, negligible functions, commitments and secret sharing; a pinned source does not imply those modules are already packed. VCVio adds typed oracle computations, handlers and probability/program-logic machinery. Its selected 4.36 release shares our Mathlib pin, but examples/widgets/native targets are not automatically suitable game imports. Hopscotch is a valuable game-hopping design reference on an older dependency stack. Prefer these proof frameworks to treating the earlier cryptography game candidates, which we have not built, as finished courses. [CSLib crypto](https://github.com/leanprover/cslib/tree/22b39634cb3dc80d829683ad1f65c5680b722309/Cslib/Crypto), [VCVio](https://github.com/Verified-zkEVM/VCVio/tree/8781becff83faa559bfd1f1abf376d6e3ecd8f2d), [Hopscotch](https://github.com/ravst/Hopscotch).

Biology has genuine reusable Lean components, although no matching GameServer bioinformatics course was identified. lean-biology offers an Init-only DNA alphabet/list/complement core; RNA, reverse-complement list lemmas, motif counts and a validated codon table remain new work. PhyloLean supplies mathematical phylogenetics. NeedlemanWunschLean and LeanAlign are alignment donors with different porting and native-code issues. This supports a new educational game, not a claim that Lean already has a comprehensive bioinformatics platform. [lean-biology](https://github.com/richardsondx/lean-biology/tree/15abe22f7933db976cee4e9fc68c64cf48964028), [PhyloLean](https://github.com/CODEPhylo/phylolean/tree/2c000825d98cc6be90f7625b918c2cf889398c64), [NeedlemanWunschLean](https://github.com/CuteSurtr/NeedlemanWunschLean), [LeanAlign](https://github.com/TheFangLab/LeanAlign).

For Bitcoin, choose the fork as one canonical dependency rather than importing two diverged namespaces. The inspected btclean revision adds executable Script and chain-rule material beyond upstream's smaller protocol components. It is still not a proof of complete equivalence with Bitcoin Core. [btclean](https://github.com/Roasbeef/btclean/tree/974a06a338b4acff0ea40cd2b14cb07f5d142e56), [btc-verified](https://github.com/ProofOfKeags/btc-verified/tree/d16a5c322271f034653733cef0b09f8ac12e7f4d).

## Game Theory: proposed progression

Use a first university course as the core, then mark specialist extensions clearly. The organization is comparable in breadth to [MIT 14.12's calendar](https://ocw.mit.edu/courses/14-12-economic-applications-of-game-theory-fall-2025/pages/calendar/); write original examples and prose rather than copying a course's exercises.

| World | Subject and examples | What the learner should prove | Reuse / missing work |
|---|---|---|---|
| GT1 | Players, actions, profiles, preferences and payoff tables | A unilateral update preserves every other player's action; distinguish utility, payoffs and social welfare | Microeconomics bridge; selected strategic-game definitions |
| GT2 | Strict/weak dominance and iterated elimination; Prisoner's Dilemma | Check dominance against every opponent profile; state whether strict improvement somewhere is required | Inspect library convention; new small exercises |
| GT3 | Best responses and pure Nash; coordination, stag hunt, battle of the sexes | Characterize pure equilibria; show both players' welfare comparisons; distinguish stability from efficiency | EconCSLib core and examples, with semantic corrections above |
| GT4 | Lotteries, independent randomization and expected utility | Normalize a finite distribution; compute expected payoffs; separate mixed and correlated profiles | Finite distributions/Mathlib; new probability bridge |
| GT5 | Mixed Nash; matching pennies and rock–paper–scissors | Verify a proposed mixture and deviation inequalities; use linearity to connect pure and mixed deviations; handle boundary probabilities | Mixed-strategy infrastructure; small rational examples first |
| GT6 | Two-player zero-sum games and minimax | Verify saddle-point bounds and a finite minimax application; distinguish pure saddle points from mixed values | Selective minimax modules after statement/dependency audit |
| GT7 | Extensive form, histories and backward induction | Solve finite perfect-information trees; explain why a Nash equilibrium can contain an off-path noncredible action | Tree infrastructure; game-specific SPE predicate |
| GT8 | Subgames, credible plans and bargaining | Prove subgame perfection on the relevant tree; add a finite-horizon bargaining example | New lesson progression; reuse tree lemmas |
| GT8a | Chance moves and imperfect information | Enforce the same action at indistinguishable histories; compute chance payoffs; distinguish mixed and behavioral strategies and the perfect-recall condition | Essential bridge before Bayesian/signaling worlds; selective information-set infrastructure |
| GT9 | Repeated interaction | Finite repetition first, then discounted repeated games; verify a stated incentive inequality under explicit discount assumptions | Finite core before infinite-horizon library reuse |
| GT10 | Private information and Bayesian games | Define types, priors and contingent strategies; compute interim utility and verify a small Bayesian equilibrium | MathEconLib candidates; probability and information bridge |
| GT11 | Signaling and beliefs | Check a small pooling/separating assessment, on-path Bayes consistency and sequential rationality | Additional formalization likely; PBE variants need explicit definitions |
| GT12 | Auctions and mechanism design | Prove truthful bidding for a specified second-price setting; explain exactly which valuation/payment assumptions are used | Selected auction modules; no blanket revenue-equivalence claim |
| GT13 | Correlated equilibrium | Verify obedience inequalities for a genuine distribution and compare it with independent mixing | Distributional MathEconLib material or a small new finite interface; not the point-mass alias |
| GT14 | Cooperative games and matching | Compute a small Shapley allocation/core condition and prove a finite matching stability property | Optional EconCSLib/MathEconLib modules |
| GT15 | Potential, congestion and evolutionary games | Identify a potential function; show improvement terminates in a finite example; distinguish Nash and evolutionary stability | Optional specialist extension |
| GT16 | Why equilibria exist | Trace finite mixed Nash through simplex geometry and a proved fixed-point result; state finiteness/nonemptiness explicitly | Advanced capstone, not a mandatory topology detour for GT5 |

First pilot: GT1–GT3 in roughly 12–20 carefully staged levels. First substantial release: GT1–GT8a, with the Bayesian/repeated-game branch following. Level counts are planning ranges, not authored content. Let learners verify concrete equilibria before asking them to follow a general existence proof. Rational mixtures make small examples executable; real-valued general theorems can remain symbolic. Ordinal utility from Microeconomics alone does not justify expected utility over lotteries: supply the probability and cardinal-utility assumptions when introducing mixtures.

For more game types, normal-play Nim/Sprague–Grundy is a good separate elective rather than another name for economic game theory. The inspected [CombinatorialGames source](https://github.com/vihdzp/combinatorial-games/tree/27824221dc70dd3702861d43c422732b384f226f) is on Lean 4.38.0-rc2 and needs a selective backport or a later engine decision. Stochastic games/Markov decisions are another later branch. [Econlib](https://github.com/danlyng/Econlib/tree/d7bd9477476cade1c6695c8891746048ceddc52f), on 4.29, offers advanced examples; [Brouwer](https://github.com/math-xmum/Brouwer/tree/0733484a2d5abc562d22dadd403e8a9006730448), on 4.35, is a fixed-point/existence proof donor. Neither should burden the first pilot.

## Cryptography: proposed progression

Make the educational object the **security experiment and its proof**, alongside functional correctness of established constructions. An observer is quantified over a specified interface, from a PMF-valued function in CSLib to an adaptive oracle computation in VCVio. Every theorem states the primitive assumption, oracle access, randomness and quantitative resource conditions it actually needs. A query limit alone does not establish polynomial-time admissibility. A real implementation, an ideal oracle and a security assumption must never be silently identified.

| World | Subject | Concrete exercise / formal boundary |
|---|---|---|
| CR1 | Bytes, bitstrings, finite probability and randomness | Prove XOR identities and distribution normalization; bridge deterministic outputs and randomized computations |
| CR2 | Encryption correctness and perfect secrecy | Derive one-time-pad correctness and the equality of ciphertext distributions under the stated fresh uniform-key model |
| CR3 | Experiments, advantage and oracle access | Define an experiment, its result event and a typed query interface; distinguish single use, multiple queries and adaptive queries |
| CR4 | Stateful oracles and game transformations | Preserve observable distributions under a justified handler transformation; track logs, counters and failure explicitly |
| CR5 | Pseudorandom generators/functions/permutations | Read real/ideal definitions and prove an established composition result from stated assumptions; distinguish concrete bounds from asymptotics |
| CR6 | Symmetric encryption and authenticated encryption | State correctness, confidentiality and authenticity separately; trace an established encrypt-then-authenticate security proof with its exact conditions |
| CR7 | MACs and digital signatures | Formalize message-query access, freshness and a verification-success event; prove correctness and apply an established security theorem |
| CR8 | Hash functions and commitments | Separate deterministic hash computation from resistance assumptions and random-oracle idealization; prove commitment correctness and stated properties |
| CR9 | Public-key encryption and hybrid encryption | Verify key/encapsulation/decapsulation interfaces and KEM–DEM correctness; apply a published reduction under named assumptions |
| CR10 | Key agreement and authentication | Model sessions, transcript binding, identities and agreement properties; distinguish agreement from secrecy and authentication |
| CR11 | Identification and zero knowledge | Specify completeness, soundness and the intended zero-knowledge notion; reuse a checked protocol theorem with explicit model assumptions |
| CR12 | Secret sharing and multiparty computation | Prove finite reconstruction and the stated privacy condition; separate threshold sharing from a full MPC protocol |
| CR13 | Post-quantum cryptography | Teach standardized KEM/signature interfaces and correctness using established specifications; expose the assumptions of imported security results |
| CR14 | Implementation and protocol boundaries | Trace encodings, domain separation, randomness lifecycle and test-vector interoperability; distinguish mathematical security from side-channel or systems assurance |

This outline covers the principal topic families without claiming that one short game proves the security of every standard. RSA/DH/ECC, AES/SHA and standardized post-quantum schemes can appear as precisely specified examples/interfaces; a theorem about an abstract primitive is not a verification of its optimized implementation. Advanced proof-system, protocol-composition and quantum-security material should be separately labeled extensions.

First pilot: CR1–CR3, using the already-pinned CSLib probability/OTP material and one selective VCVio oracle import. CSLib's PMF has total mass one; VCVio's distribution semantics can include missing mass/failure. Keep these interfaces explicit until a bridge is proved for the selected total finite computations. Do not assume every example file is lightweight: the inspected VCVio OTP example imports a proof widget. The older cryptography GameServer candidates remain optional donors for individually reviewed correctness/security-proof lessons, not the default whole-course integration.

## Bioinformatics: proposed progression

Lean can represent biological alphabets, sequences, trees, probability models and algorithms. A proof establishes a property of the encoded model; it does not by itself establish an empirical biological hypothesis. Use small synthetic fixtures, no patient data or live databases. This is an algorithms-and-models course, broadly informed by [MIT's computational biology syllabus](https://ocw.mit.edu/courses/6-047-computational-biology-fall-2015/pages/calendar/), not a replacement for its experimental material.

| World | Subject | What the learner should prove |
|---|---|---|
| BI1 | DNA/RNA alphabets, sequences and orientation | Complement is an involution; reverse complement twice returns the original sequence |
| BI2 | Counts, motifs and k-mers | Length/count invariants and small motif-window properties; state whether positions overlap |
| BI3 | Codons, reading frames and translation | Frame/index bounds and a specified codon-table property; distinguish a formal table from universal biology |
| BI4 | Hamming/edit distance and scoring | Hamming distance on equal-length sequences; symmetry or bounds for the chosen distance; separate edit cost from an alignment score |
| BI5 | Global alignment | Define a valid alignment, prove its projections recover both sequences, then derive the optimal-substructure recurrence |
| BI6 | Dynamic programming and traceback | Establish table invariants, the relationship to the specification and traceback correctness on short inputs |
| BI7 | Local alignment and affine gaps | Explain changed boundary conditions and gap-state invariants; do not imply that a global-alignment proof already covers them |
| BI8 | Exact indexing and sequence search | Verify a small exact-match or k-mer index; distinguish a complete search specification from a heuristic search method |
| BI9 | Sequence probabilities and HMMs | Check a finite likelihood calculation; compare forward summation with Viterbi maximization under an explicit model |
| BI10 | Phylogenetic trees and distances | Prove rooted cluster/tree invariants and small Robinson–Foulds distance properties; distinguish tree mathematics from inferred history |
| BI11 | Evolutionary/population models | Explore a small finite Markov or inheritance model and its stated assumptions; add coalescent material only after its probability prerequisites |
| BI12 | Assembly, expression and networks | Optional graph-assembly invariants and a small statistical/network-model exercise, each with its own specification |

First pilot: BI1, BI2 and BI4, followed by the specification half of BI5. Prefer the small Init-only sequence foundation. Reuse or port a generic alignment proof once its exact alignment/scoring conventions are understood; score optimality alone proves neither biological homology nor statistical significance. Do not couple the first course release to SIMD, a large external dataset or a full sequence-analysis pipeline. PhyloLean is a promising later branch, not a prerequisite for DNA exercises. RNA folding, multiple alignment, motif learning and large-scale genomics are further modules, not claims of current library coverage.

## Bitcoin: proposed progression

Target a **versioned consensus specification** and the relationship between bytes, executable validation and mathematical statements. It needs a larger curriculum than a transaction-serialization game. Treat signature/hash verification at a clearly stated boundary, using established specifications and fixtures. The PoW world checks headers, targets and accumulated work; it does not require mining.

| World | Subject | Concrete proof / scope |
|---|---|---|
| BT1 | Bytes, bitvectors and integer encodings | Little-endian round trips and fixed-width length properties |
| BT2 | CompactSize and parsers | Encode/decode properties with exact bounds, trailing-byte behavior and canonicality conditions |
| BT3 | Transaction structures | Inputs, outputs, outpoints, amounts, versions and locktime; distinguish parsed syntax from valid transactions |
| BT4 | Transaction serialization and identifiers | Legacy/witness serialization, txid/wtxid and deterministic hash boundaries |
| BT5 | UTXO transitions | Lookup/spend/create behavior in a guarded transition, no double consumption, amount and fee accounting under exact premises; raw state updates alone do not perform these checks |
| BT6 | Script syntax and machine state | Parse tokens, understand stacks and trace elementary stack/arithmetic/control operations |
| BT7 | Script execution semantics | Prove small step/run properties and correct error propagation; distinguish opcode classes from whole-program validity |
| BT8 | Spend validation | Separate scriptSig/scriptPubKey rules, P2SH and witness-program dispatch with activation flags |
| BT9 | Signature verification and signature hashes | Trace the specified message construction, checker interface and legacy/witness/Taproot distinctions |
| BT10 | Absolute/relative timelocks and sequence semantics | Verify small eligibility calculations with the relevant height/time context |
| BT11 | Blocks, coinbase and commitments | Block serialization, transaction inclusion, Merkle/witness commitments and exact coinbase premises |
| BT12 | Block transaction connection | Compose ordered UTXO transitions and check value/subsidy/fees, weight and signature-operation conditions where specified |
| BT13 | Headers, targets and difficulty | Validate the compact target representation and target bounds; reason about the specified retarget arithmetic |
| BT14 | Chain context and accumulated work | Previous-block relationships, contextual time/height checks, valid-chain predicates and the specified work comparison |
| BT15 | Historical activation and consensus versions | Associate each rule with network, height/time and activation state; handle historical exceptions explicitly |
| BT16 | Conformance capstone | Relate one selected executable validator to its formal predicate and fixed fixtures; identify every remaining implementation/specification boundary |

Begin with BT1–BT4 and a small BT6–BT7 preview. The fork is Lean 4.34.1; upstream is 4.30.0-rc2. Neither has been ported or built in our 4.36 environment for this plan. A source-only local import count suggests the useful granularity: Script.Token 2 modules, CompactSize 6, Transaction.Tx 18, Interpreter.Eval 23, full ScriptCheck 91, ValidChain 171, aggregate BtcLean 412, excluding external libraries. These counts motivate selective imports; they are not memory benchmarks.

The fork's generated opcode classification checks explicitly reference Bitcoin Core **v28.0**. The fact that all 256 byte values are classified does not prove full Script equivalence. Its `ConnectBlock` notes explicitly separate executable/predicate correspondence from Core equivalence. Its upstream-linked CI badge is not evidence of a successful fork-tip build. [Opcode check](https://github.com/Roasbeef/btclean/blob/974a06a338b4acff0ea40cd2b14cb07f5d142e56/BtcLean/Script/Interpreter/CoreOpcodeCheck.lean), [ConnectBlock boundary](https://github.com/Roasbeef/btclean/blob/974a06a338b4acff0ea40cd2b14cb07f5d142e56/BtcLean/Consensus/ConnectBlock.lean).

Choose and record the intended Core/network/rule-set baseline before authoring. Core v32.1 was a newer inspected comparison point; porting a v28 fixture set does not establish v32.1 conformance. Build a rule-coverage matrix with columns for specification/BIP, network and activation, parser, executable check, theorem, fixtures and missing cases. Distinguish current rules from historical-chain acceptance. This matrix, rather than a repository slogan, determines when “all consensus rules” is defensible. [Bitcoin Core releases](https://github.com/bitcoin/bitcoin/releases), [BIPs](https://github.com/bitcoin/bips).

The coverage matrix should explicitly include P2SH (BIP16), duplicate-transaction handling and historical exceptions (BIP30), coinbase height (BIP34), strict DER (BIP66), CLTV (BIP65), relative locks/CSV/median-time-past finality (BIP68/112/113), SegWit and witness signature hashing (BIP141/143), NULLDUMMY (BIP147), and Schnorr/Taproot/Tapscript interfaces and execution (BIP340/341/342). Add transaction ranges and duplicate inputs, coinbase maturity/position/subsidy, Merkle and witness commitments, block weight/sigop accounting, genesis handling, retarget/network exceptions, and historical activation/context. A listed BIP is not automatically an activated consensus rule; inspect the pinned implementation's replay rules separately from historical deployment dates. These are coverage families, not a certified exhaustive checklist. [Core's versioned BIP index](https://github.com/bitcoin/bitcoin/blob/v28.0/doc/bips.md).

Make clock-dependent acceptance an explicit input/context rather than a timeless invalidity claim. Highest cumulative work is compared among valid candidates; equal-work tips need not yield a unique local choice. A v28.0 public-fixture baseline remains a baseline, not wholesale conformance to that release or to a newer one.

Wallet derivation/address UX, relay and mempool policy, peer networking, mining operations and Lightning can be separate appendices. They are not interchangeable with consensus validity. The fork's Goose/Perennial result is partial correctness of NewEngine/Execute in a modified btcd branch under explicit translation, Go-semantics, primitive, package-state, input and flag assumptions. Its separate transaction C adapter is unnecessary in the browser course. Neither is a complete Core-node equivalence theorem. [Go proof boundary](https://github.com/Roasbeef/btclean/blob/974a06a338b4acff0ea40cd2b14cb07f5d142e56/Verification/Btcd/README.md).

## The foundations idea: determinacy, choice and analysis

The name is **axiom of determinacy (AD)**, not determinism. It concerns certain infinite, two-player, perfect-information, win/lose games: players alternately choose natural numbers, producing an infinite sequence, and a payoff set determines who wins. A game is determined when one player has a winning strategy against every strategy of the other. **AD asserts this for every payoff set A ⊆ ℕ^ℕ.** This is different from finding Nash equilibria in economic games. [Stanford overview](https://plato.stanford.edu/entries/large-cardinals-determinacy/).

Finite backward induction and Borel determinacy are theorems in ordinary choice-based mathematics. **Unrestricted AD is incompatible with full AC over ZF.** Restricting the payoff sets matters: determinacy for Borel sets does not assert determinacy for every set. Manthe has a genuine Lean development of Borel determinacy, including a definition of Gale–Stewart games; this is an unusually good source for the bridge worlds. Its older compiler/dependency pin still needs a port. [Published formalization](https://afm.episciences.org/17712), [source](https://github.com/sven-manthe/A-formalization-of-Borel-determinacy-in-Lean/tree/42bc874b2357ca7e7573b31854a0d09761e11e41).

The “two balls” result is **Banach–Tarski**: using nonmeasurable pieces, a ball admits paradoxical decompositions into pieces rearrangeable into copies of the original. It is not physical duplication of matter. Full AC is sufficient for the classical result, but do not teach it as simply equivalent to full AC. On the ZF+AD+DC branch, trace Lebesgue measurability from sets of reals to subsets of ℝ³. Two disjoint subsets each equidecomposable to a ball by measurable pieces would force 2V ≤ V for its positive finite volume V, ruling out the paradox. The Baire property alone is not this measure argument. [Choice's role](https://www.cambridge.org/core/books/abs/banachtarski-paradox/role-of-the-axiom-of-choice/841C4EFA163CA31509B780EF09677BF0).

A useful shared bridge into analysis is **dependent choice (DC)** and its precisely stated consequences, rather than claiming AC or AD is needed to construct all elementary analysis. AC implies DC. For the alternative branch explicitly use **ZF + AD + DC**, or a separately justified model-relative result. Do not claim plain AD automatically implies DC. A 2024 specialist conference describes even the implication to dependent choice for reals as an open problem; that is enough reason not to put the implication in a lesson without a current authoritative theorem. The result for AD in L(R) has additional hypotheses. [Specialist statement](https://www.uni-muenster.de/MathematicsMuenster/events/2024/ESTC2024SA.shtml), [L(R) theorem](https://www.cambridge.org/core/journals/journal-of-symbolic-logic/article/abs/the-axiom-of-determinacy-implies-dependent-choices-in-lr/89D5A8B9741655942B9011CAC87BE932).

Two bonus bridge worlds fit the main Game Theory course: finite win/lose strategies, then infinite plays and open/Borel payoff sets. The rest deserves a **separate advanced game**, because it needs set-theoretic syntax, models, measure theory and assumption tracking, rather than more economic equilibrium examples.

| World | Proposed content | Honest proof target |
|---|---|---|
| FO1 | Finite choices and strategies | Finite examples and backward induction; bridge from the main course |
| FO2 | Infinite plays and payoff sets | Distinguish a strategy from a play; prove elementary open/closed-game facts using an appropriate existing development |
| FO3 | Borel determinacy | Trace the stated theorem's hypotheses; use a verified port for applications before attempting its deep proof as lessons |
| FO4 | ZF, AC, DC and object-level theories | Express the axioms in an internal formal language; separate implication, satisfiability and relative consistency |
| FO5 | The choice branch | Follow a selected choice implication and the existence of an undetermined game, with dependencies visible |
| FO6 | Paradoxical decomposition | Finite equidecomposition and free-group ingredients; a formal Banach–Tarski capstone is a substantial optional port |
| FO7 | The determinacy branch | Work conditionally in an explicitly encoded theory; trace regularity conclusions and the relevant measure argument |
| FO8 | Analysis and weaker choice | Trace DC and an exactly specified Baire-category/sequence-construction result in both branches; distinguish proof dependencies from logical necessity |

There is a usable Banach–Tarski source by aetilley on Lean 4.25. Its endpoint states two disjoint subsets of the closed unit 3-ball each finitely equidecomposable to the ball, allowing all isometries; that is the exact statement to teach if reused. Do not silently upgrade it to a different rotation-only/partition formulation. A separately found Bergschaf endpoint contains a placeholder, so it is not the preferred proof donor. [Inspected theorem](https://github.com/aetilley/banach-tarski/blob/a920deea0a3f3207049f8201fc1e7a0bb8cf4c93/BanachTarski/Basic.lean#L2577).

**Implementation boundary:** adding a global Lean `axiom AD` about the ordinary full types alongside the usual choice-based imports would make the intended theory inconsistent. Making that same refutable ambient statement a local premise only makes the resulting implications vacuous; it does not switch foundations. Use an object-language theory/derivation or model-relative formalization, keeping AC and AD inside that representation. Mathlib's `ZFSet` in `SetTheory/ZFC` explicitly validates choice and is not a ready model of ZF+AD. FormalizedFormalLogic/Foundation has a ZF/ZFC separation worth investigating, but its selected version is newer than our engine and it supplies no ready AD course. The existence/consistency of a suitable model is not granted by merely defining its syntax. [Mathlib ZFC boundary](https://leanprover-community.github.io/mathlib4_docs/Mathlib/SetTheory/ZFC/Basic.html), [Foundation ZF definitions](https://github.com/FormalizedFormalLogic/Foundation/blob/933e214763d6442a571cc18a19d666cb9f2867ae/Foundation/FirstOrder/SetTheory/ZF/Basic.lean).

An axiom listing tells us what a particular Lean proof uses; it does not establish that those axioms are mathematically necessary. In particular, a `Classical.choice` dependency can enter through the chosen proof of excluded middle. The course should label “used by this proof,” “assumed by this theory,” and “known necessary/equivalent” separately.

## How to turn the proposal into reliable games later

1. **Choose one pilot and freeze its sources.** Record compiler, Mathlib, GameServer, transitive revisions and license notices. Existing matching-version libraries are first choices. Port only needed older modules; a coordinated engine upgrade is a separate catalog-wide decision.
2. **Write a coverage map before lessons.** Each world gets definitions, theorem statements, prerequisites, source provenance and a small example. For Bitcoin add rule-version/activation coverage; for biology add model/empirical boundaries; for cryptography add oracle and assumption interfaces; for foundations add object/meta-level labels.
3. **Review semantics independently.** Check all-player quantifiers, nonempty strategy/menu conditions, positivity, finite/infinite horizons, conditional branches and real versus ideal objects. A theorem proved from an overly strong hypothesis, a point-mass proxy or a bundled conclusion is not automatically the lesson advertised.
4. **Prove the pilot in the stock source build.** No new admissions or unexplained axioms. Audit chosen theorem endpoints and their transitive assumptions before proof erasure/packing; a textual search alone cannot establish this. Keep ordinary compute/check exercises small and use the kernel or an audited certificate path where native-only tactics are unavailable.
5. **Measure one useful native/browser slice before expanding.** Same packed content, correct/empty/invalid proofs, hover/hints, revisit, save/reload and a long session. No Python proof service, remote oracle, C/SIMD/FFI dependency or external data at runtime. Signature/hash primitives and simulations must have an explicit pure or supplied-interface boundary.
6. **Set a resource budget from controlled pilot measurements.** Record cold/warm readiness, p50/p95 where enough samples exist, sampled/peak memory distinction, import closure and restart behavior on a named machine. Existing Physics observations around 4.1 GiB and tens of seconds are a warning, not a target or a controlled baseline. Keep first worlds light, share compatible import headers and leave large existence/measure-theory modules for optional capstones. Do not promise a numerical improvement before measuring it.
7. **Expand only after the pilot gate.** First finish the core undergraduate progression; advanced worlds can follow individually. Translate stable prose into all ten app languages, preserving Lean/code/math and reviewed domain terminology. Maintain a glossary and record native-speaker review separately. Generate covers only when implementing.
8. **Ship through the existing shared catalog.** Put these subject courses in University courses with visible prerequisites. Preserve one identity/order/credit/translation/cover configuration for APK and web; update source archives and notices. Sign the APK, verify all new references on both runtimes, check content parity and commit the reviewed release.

The next implementation decision should authorize a **small Game Theory pilot**, not all worlds in this document. Its exit evidence determines whether selective EconCSLib reuse or a smaller teaching-facing adapter is the better foundation. Bitcoin codecs/Script, DNA and probability/oracle pilots can then be scoped using the same evidence-driven process. No game, dependency pin, application catalog, release artifact or signing state was changed as part of this planning task.
