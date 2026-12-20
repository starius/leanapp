# Teaching review of Game Theory and Bitcoin Consensus

## The starting point

The reader knows basic Lean and may have played no other Lean Offline game.
The first time a concept or a symbol matters, a student should be able to
answer three questions from the lesson itself. What does it mean? How does
it act on a small example? Which part of the current goal uses it?

At revision `cc1a226`, all 165 levels had an introduction and exactly one
visible hint. None had a hidden hint. In Game Theory, the first hint gave
the payoff pair and the remaining tactics together. In Bitcoin, the first
introduction supplied the calculation and `rfl` without showing how byte
positions determine the calculation. In a native replay of the original
Dominance 1, the opening hint disappeared after `intro opponent`. Neither
Boolean case had a hint of its own.

The revised first lessons give the student a table to reason from. In
[Profiles 1](../courses/GameTheoryGame/Game/Levels/Profiles/L01.lean), read
one off-diagonal cell as an example, then reverse the firms’ roles. In
[Bytes 1](../courses/BitcoinGame/Game/Levels/Bytes/L01.lean), a two-byte
field first stores 7. For 500, division by 256 gives one group and 244
units. The units go first. The table shows why the transmitted list is
`[244, 1]` and why swapping those bytes changes the value.

## First-use checklist

These checks come from reading the original goals, reference proofs and
model definitions. Each row identifies a point where an unfamiliar term,
argument order or proof step could otherwise force a guess. Earlier worlds
of the same course can supply the indicated background. The optional
strategy branch starts after Bargaining, so it cannot rely on the rest of
the equilibrium course.

### Game Theory

| World | What the student needs before the next proof step |
|---|---|
| Profiles | Decode rows, columns, action Booleans and player indices separately. Connect the two coordinates to `.1` and `.2`. Explain a witness, the remaining `?_` goal and how `constructor` splits `∧`. |
| Dominance | Hold the opponent fixed. Explain how `∀`, `intro` and `cases` exhaust two choices. Give the convention for weak dominance, including ties, and identify which alternatives survive deletion. |
| PureNash | Explain why each player compares its own payoff against **unilateral** changes. Relate the indexed game to this pair of inequalities via `strategic_iff`. Contrast that test with changing both firms’ actions together. |
| Lotteries | Show that `prob p` means two bounds. Read `lottery p x y` with complementary weights. Explain why ranking outcomes alone cannot justify averaging utility and when independent probabilities multiply. |
| Mixing | Translate the matching-pennies payoff signs into nested averages. A coin with probability zero or one represents a pure choice. Explain how nonnegative weights preserve the two upper bounds and introduce the three hand constructors. |
| Minimax | Read the four parts of `fairSaddle` in order. To compare two proposed values, play each guaranteed row against the other guaranteed column. Explain the two resulting inequalities before `linarith`. |
| Trees | Distinguish one fixed move from a function of an observation. Describe what the incumbent would do after entry even if the entrant stays out. Work backward from payoffs at that decision. |
| Bargaining | Explain the extra continuation condition in `entrySPE`. Write down both offers, the rejection outcome and a responder’s answer to **each** possible offer before checking the proposer’s deviation. |
| Information | Explain why indistinguishable histories require the same action. Compare choosing one plan in advance to tossing a fresh coin at each visit. Enumerate which histories give different answers. |
| Repetition | Separate the known final round from discounted future rounds. Derive the weights `1-d` and `d` in `grimOK`. The incentive calculation assumes the specified continuation payoffs. |
| Bayesian | Label type, purchase and product performance separately. Show why summing two equally likely outcomes doubles an expectation. The buyer sees the type, the seller chooses simultaneously and one deviation holds the other plan fixed. |
| Signaling | Distinguish productivity, message, belief and hiring. Explain the cost and wage, the likelihood of each signal, why the denominator is nonzero and which function each incentive test holds fixed. |
| Auctions | Decode `bidGain value bid rival`. The modeled bidder wins ties and pays the rival bid. Split on whether the alternate and truthful bids win before comparing the two surpluses. |
| Correlation | Draw the joint mass table. Sum a row and a column to find marginals. For each recommendation compare following it with switching, using the same weights. Reverse the coordinates for the second player. |
| Coalitions | Show how both outside options bound a feasible share, how arrival order changes marginal contributions and why a blocking pair must improve both partners’ outcomes. |
| Potential | Distinguish individual cost, total cost and potential. A shared road contributes `1+2` to the potential, while the two drivers pay `2+2`. For a tied resident and mutant, state the second comparison required for stability. |
| Existence | Separate signed gains from their positive parts. Prove the normalizing denominator positive. Explain the arguments and projections of `fixedBest` before `mixed_bound`. The result assumes a fixed point for a two-action game. |
| FiniteGames | Explain why one winning opening differs from a reply chosen after observing the opening. Keep the equation from `cases e : row false`. Assemble two reply witnesses into a single contingent plan. |
| InfiniteGames | A run maps positions to natural numbers. II’s turn number zero is at position one. A win at position `n` needs a prefix of length `n+1`. These are examples of open sets. Unrestricted determinacy is discussed only. |

### Bitcoin Consensus

| World | What the student needs before the next proof step |
|---|---|
| Bytes | Explain bits, the 256 possible byte values, field width, byte weight and wire order. Read `little width value`, `BitVec`, `some (value, rest)`, `none`, `++` and the arguments of the size and round-trip rules. |
| Lengths | Separate the CompactSize marker from its payload. Explain why the shortest form matters and how a prefix parser differs from a whole-message check. Identify which hypothesis changes under `rw … at`. |
| Transfers | Connect an outpoint to an earlier transaction ID and a zero-based output index. Explain the payment example, satoshis, repeated inputs and the difference between individual and aggregate value bounds. |
| Encoding | Show the order of serialized fields. Distinguish `[]` from `[[]]`, count from data length, a witness marker from a script opcode, and the two byte sequences used for transaction identifiers. |
| Coins | Draw the before and after views. Explain the maturity boundary, fee and sufficient-funds condition. Read `bind` and `map` as continuing a successful lookup. A missing coin and a failed update have different causes. |
| Tokens | Mark the opcode, payload and remaining program. Show what a length-prefixed push consumes, how `op :: bs` counts the opcode and why Script’s negative zero is false. |
| Machine | Trace the stack with its top on the left. Each item is a byte list. Separate an execution error from a successful execution with a false top element. Explain the conditional branch, dummy item and role of `decide +kernel`. |
| Spending | Identify the unlocking and locking programs. Decode the active-rule flag, nesting flag, version and program length in `route`. Selecting a path leaves further spend checks to perform. |
| Signatures | Separate valid encoding, a matching key and a supplied verification result. Account for the 106-byte offset before `drop` and `take`. Count the Taproot message field widths before hashing. |
| Clocks | Label the arguments of `oldEnough`. Compare absolute and relative thresholds, heights and timestamps, the median before creation and the parent median. Decode bit 22 and the units of 512 seconds. |
| Commitments | Count six header fields. Explain coinbase position and the height prefix. Trace the last leaf of an odd Merkle level and distinguish a missing witness commitment from a mismatched one. |
| Connection | Follow a newly created coin into the next spend. Show when reordering fails. Distinguish subsidy, fees and the permitted claim. Explain natural-number subtraction, weight and operation cost. |
| Headers | Split the compact field into exponent, sign and coefficient. Account for the three coefficient bytes before shifting. Separate the expected field test from comparing a supplied digest with an inclusive target. |
| Histories | Read the length, work and validity fields. Parenthesize the work denominator as `target + 1`. In a tie, apply each conditional comparison to proof of the other candidate’s validity. |
| History | Distinguish activation height, replay flags and hash-specific exceptions. Explain the ancestry flag. A true `enforce30` result calls for an explicit check and leaves its outcome open. |
| Evidence | Separate a fixture from a universal statement. Explain record update syntax and project the fourth conjunct of `Within`. The equivalence covers four checks on supplied measurements, with full node validation outside its scope. |

## How to test the hints

GameServer matches a stored target and local declarations against the
current goal, allowing renamed variables. Extra declarations are allowed
by default. A strict match can separate two steps that add a hypothesis
while keeping the same target, but it cannot distinguish every pair of
states. The client reads the first active goal, suppresses a visible hint
repeated from the preceding step and reveals one hidden hint at a time.
It uses the previous step when the last command fails. Help is saved by
proof step.

For each tested prefix, check the visible concept before revealing any
help. Reveal the reasoning, then the specific command. Execute that command
and check the next active goal, including after the first of several goals
closes. Try a different name after `intro` or `have`. The translated hint
must still refer to the name the student used. An invalid command should
preserve revealed help and leave the next hint available.

One early draft of Lengths 6 matched two hint sequences after `cases`.
The old opening advice reappeared before the closing step. Combining that
last case split with reflexivity removed the ambiguous state. Replaying
the revised proof with `have parsed` produced
`rw [same, read_compact] at parsed` followed by `cases parsed <;> rfl`.

## Checks on the first revised lessons

The initial teaching check used English source snapshots and generated
introductions with the 0.9.0 client and Lean 4.36.0 libraries. Native
checks exercised each unfinished prefix in Profiles 1–4, Dominance 1,
Bytes 1–5 and Lengths 6. Each final suggestion was run as a command.
Two runs deliberately used student-chosen names, `opponent` and `parsed`.

In Chromium 159, the desktop interface completed Profiles 1, Dominance 1,
Bytes 1, 4 and 5, and Lengths 6. Across 14 active proof states, **28 clicks**
revealed one additional hint each. Both initial tables rendered as HTML
tables inside the chat pane. The payoff table had all four ordered pairs
in the expected cells. The byte table labeled the low and high rows and
showed weights 1 and 256, byte values 244 and 1, and contributions 244 and
256. The first level reopened with its saved help. All HTTP requests stayed
on the local origin.

A separate desktop run submitted an invalid command after revealing the
first hidden hint of each renamed intermediate goal. Both levels kept the
earlier explanation visible, left the final command hidden and let the
student request it and continue. Both proofs then completed. These checks
sample the teaching interface and the tested paths. They do not establish
coverage of arbitrary proof styles, every translation or an Android device.

## Checks across the packed courses

The [native hint replay](../tools/course_hint_cases.py) with
`--all-levels` completed all 83 Game Theory and 82 Bitcoin proofs from
the revised packages. It checked **535 unfinished proof states**, 395 in
Game Theory and 140 in Bitcoin, including the initial goal of each
level. At each state it read the first active goal as the interface does,
discounted repeated visible advice, found one fresh visible hint and at
least two distinct hidden hints, and ran the last suggestion. Each final
suggestion matched the next reference command. Separate replays exercised
the student-chosen names above.

This check catches missing advice after a tactic, accidental duplicate
matches and stale commands. Reading the lesson and the intermediate hints
is still necessary to judge whether they explain the subject. The
[browser check](../web/tests/browser-course-hints.mjs) covers the display,
reveal and persistence behavior on the sample paths.

## Translation checks

The revised English templates contain 1,115 Game Theory messages and 609
Bitcoin messages. Across nine languages, the 18 catalogs contain 15,516
translations. Of these, 2,151 kept an existing translation with the same
English text and protected code. The other 13,365 were translated in the
context of the revised lessons.

The [catalog checker](../tools/i18n_tool.py) checked each file against the
packed English template, including placeholders and table structure.
We also checked the numerical content of all 22 teaching tables. For
example, the Korean stack diagram reads “2 위에 3” for “3 on top of 2”.
The order of the numerals changes, and 3 remains on top.

For each language we [expanded the hints](../tools/localize_hint_cases.py)
returned by native Lean at all 535 unfinished proof states and seven
additional states on the two paths with renamed variables. All 4,878
comparisons kept one fresh visible hint, distinct hidden hints and the
same final command as the corresponding English proof step. This checks
the rendered strings independently of the browser. A native-speaker
review of the prose is still pending.

## Final interface checks

The first localized desktop runs exposed a problem in the payoff table.
The Russian table needed 342 pixels and the Ukrainian table 382 in a
309-pixel lesson pane. The [shared Markdown component](../client/wide-math.patch)
now wraps long labels and separates cells with padding and borders.

After rebuilding, Chromium 159 exercised the six sample levels in English,
Russian and Ukrainian, each in a fresh profile. Each run visited 14
unfinished proof states and revealed 28 hints one click at a time. Two
invalid commands per run left the existing hints visible and the final
suggestion hidden. The first lesson restored its saved help. All HTTP
requests stayed on the local origin. In each language the suggested
commands used the names `opponent` and `parsed` chosen by the student.

Both first-lesson tables retained their headers and values in all three
languages. At 1440 × 1000 they fit the desktop chat pane. A separate
390 × 844 layout check loaded the APK’s mobile JavaScript and styles in
Chromium with the local web data service. Both tables fit the 354-pixel
mobile lesson area. The client assets matched the signed APK. This was a
layout check, and no Android device was tested.

The desktop edition keeps its three-column layout at narrow window sizes.
At 390 pixels wide it left only 46 pixels for the lesson, so both tables
overflowed. A phone-sized window needs the mobile layout for these tables.
