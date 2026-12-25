#!/usr/bin/env python3
"""Check the reader's teaching source, completed code and proof states in Lean.

Use --out to keep the generated Lean programs for inspection. Lessons of the
first and the optional world are also checked in their own namespace with just
their declared prerequisites. The other worlds build on each other, so their
accepted answers are checked at their place in the companion. Answers.lean
proves the statements graded there. Rejected examples must fail on the
expected lines. Excerpts for other libraries are only listed here; see
README.md for their separate check.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from textwrap import indent

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import course

SEQUENTIAL = {'specifications', 'systems', 'audits'}
LESSONS = {l['id']: l for c in course.CHAPTERS for l in c['lessons']}
WORLD_OF = {l['id']: c['world'] for c in course.CHAPTERS for l in c['lessons']}
TERMS = {t['id']: t['example'] for t in course.INVENTORY}
DEPENDENCIES = {
    'nested': ['parameter'],
    'higher-order': ['parameter', 'nested'],
    'local': ['parameter', 'nested'],
    'proposition': ['parameter'],
    'two-equalities': ['parameter'],
    'proof': ['parameter'],
    'universal': ['parameter'],
    'equivalence': ['predicate'],
    'witness': ['parameter', 'nested'],
    'assumptions': ['opacity', 'parameter', 'universal'],
    'covered': ['purchase'],
    'audit': ['purchase', 'covered'],
}
# Traces come from the learner's actual proofs immediately after these lines.
# Multiple goals appear in a single trace until a bullet focuses one of them.
STEPS = {
    'introduce': ['intro n', 'intro h'],
    'split-goals': ['constructor', '· exact hq'],
    'rewrite': ['rw [h]'],
}
EXPECTED_STATES = [
    LESSONS['goal-view']['code'],
    'n : Nat\n⊢ n < 5 → n < 5',
    'n : Nat\nh : n < 5\n⊢ n < 5',
    'case left\nP Q : Prop\nhp : P\nhq : Q\n⊢ Q\n\ncase right\nP Q : Prop\nhp : P\nhq : Q\n⊢ P',
    'case right\nP Q : Prop\nhp : P\nhq : Q\n⊢ P',
    'a b : Nat\nh : a = b\nhb : b < 9\n⊢ b < 9',
    TERMS['goal'],
]
WRONG = [
    ('example : 2 + 1 = 4 := rfl', '2 + 1 = 4'),
    ('example : Nat := false', 'Bool'),
    ('example : (3 : Nat) - 4 = 1 := rfl', '3 - 4 = 1'),
    ('example : feeCode = 4 := rfl', 'feeCode = 4'),
    ('example (n : Nat) (lo : 1 ≤ n) : n < 8 := by exact lo', 'n < 8'),
    ('example : (∃ m : Nat, ∀ n : Nat, m = n + 1) := ⟨1, fun n => rfl⟩', '1 = n + 1'),
    ('example : (none : Option Nat) = some 0 := rfl', 'none = some 0'),
    ('example (P Q : Prop) (hp : P) : Q ∧ P := by exact hp', 'Q ∧ P'),
]

# Accepted code answers of the sequential worlds, in a context that fixes
# their meaning. A long form must be the same claim as the short one.
FRAGMENTS = {
    'record-update/fill': 'example : ({}).lit = false ∧ ({}).reading = 7 := ⟨rfl, rfl⟩',
    'binder-kinds/choose-code': 'example (ok : Nat → Prop) {} : ok 3 := h',
    'signature/choose-code': '{}',
    'names/two-witnesses': 'example : {} := ⟨fun _ => 0, 1, fun _ => Nat.one_pos⟩',
    'grouping/choose-code': 'example (P Q R S T : Prop) : ({}) = (P ∧ Q ∨ R → S → T) := rfl',
    'conditional-witness/choose-code': 'example {} : ∃ a b : Nat, a < 6 ∧ b < 6 ∧ a + b = 6 := splitLarge 6 h',
    'pairs/choose-code': 'example : {} = 5 := rfl',
    'dot-calls/choose-code': 'example : {} = [3, 1].map bump := rfl',
    'nested-update/choose-code': 'example (d : Dial) (lit : Bool) : {} = setLight d lit := rfl',
    'law-field/fill': 'example (c : Catalogue) (h : c.allows 4) : 4 ∈ c.entries := {}',
    'build-record/choose-code': 'example : ({{ firstThree with {}, sound := firstThree.sound }} : Catalogue) = firstThree := rfl',
    'build-record/look-inside': '{}',
    'hidden-restriction/fill': 'example (b : Booking) : b.seat.val ∈ b.book.entries := {}',
    'bounded/choose-code': 'example (xs : List Nat) : ({}) = (∃ x ∈ xs, x < 10) := rfl',
    'nobody/choose-code': 'example : ({}) = (12 ∉ [4, 7]) := rfl',
    'option-member/choose-code': 'example (xs : List Nat) (h : {}) : xs ≠ [] ∧ FirstSmall xs := by\n'
                                 '  obtain ⟨x, hx, small⟩ := h\n  cases xs <;> simp_all [FirstSmall]',
    'indexing/fill': 'example : {} := rfl',
    'prefix/growth': 'example (old now : List Nat) (h : {}) : old.length < now.length :=\n'
                     '  Nat.lt_of_le_of_ne h.1.length_le fun e => h.2 (h.1.eq_of_length e)',
    'predicate-cases/choose-code': 'example : ({}) = Permitted 4 (.dot 3) := rfl',
    'bind-cases/choose-code': 'example (xs : List Nat) (i : Nat) (h : {}) : safeGet xs i = 0 := dite_eq_right h',
    'short-functions/choose-code': 'example : ({}) = (fun n : Nat => (· ≥ 5) n) := rfl',
    'transform/fill': 'example : {} = [6, 8] := rfl',
    'slices/fill': 'example (xs : List Nat) : {} := List.take_append_drop 2 xs',
    'windows/choose-code': '#check fun part : List Nat => {}',
    'reachability/safety': 'example : {} := by\n  intro b h\n  induction h with\n  | refl => decide\n'
                           '  | tail _ last ih => unfold Step at last; omega',
    'partial-promise/choose-code': 'example (look : Lookup) (P : Nat → Prop) (h : {}) : WhenOk look P ∧ AlwaysOk look :=\n'
                                   '  ⟨fun i n e => by obtain ⟨m, ok, p⟩ := h i; simp_all,\n'
                                   '    fun i => (h i).elim fun n p => ⟨some n, p.1⟩⟩',
    'byte-value/choose-code': 'example (n : UInt8) {} : n.toNat < 255 := by\n'
                              '  have := UInt8.lt_iff_toNat_lt.mp h; have := limit.toNat_lt; omega',
    'checked-add/choose-code': 'example (x y : U8) {} : ∃ z, addChecked x y = .ok z := ⟨_, dite_eq_left h⟩',
    'arithmetic/fill': 'example : {} := rfl',
    'navigation/one-rule': '{}',
    'outbox-cases/choose-code': '#check fun (queue : List Nat) (log : List Attempt) => {}',
}
# The text says that Lean refuses these.
REFUSED = [
    '#check (visit 4).3',
    '#check List.map [3, 1] bump',
    '#check (¬ 12) ∈ [4, 7]',
    '#check bump [3, 1]',
    'section variable (n limit : Nat) (law : n < limit) theorem t : n ≤ limit := Nat.le_of_lt law end',
    'def noLaw : Catalogue where entries := [0, 1, 2]; allows n := n < 4; sound := by { intro n h; simp; omega }',
    'def noProof : Catalogue where entries := [8, 8]; allows _ := False',
    'def noField : Catalogue where entries := []; allows := n < 3; sound _ h := h',
]


def as_command(code):
    if code.startswith(('#', 'example ', 'def ', 'theorem ', 'structure ', 'inductive ',
                        'opaque ', 'axiom ', 'section\n', 'namespace ', 'abbrev ', '@[')):
        return code
    return '#check (' + code + ')'


def in_context(key, code):
    """Turn short learner fragments into declarations without changing them."""
    if key == 'hypothesis':
        return f'example (n : Nat) {code} : n < 4 := h'
    if key in {'implication', 'both', 'either', 'negation'}:
        return f'#check (fun (n : Nat) => {code})'
    if key == 'matching':
        return 'def unwrap (a : Option Nat) := match a with\n| none => 0\n' + code
    if key == 'first-entry':
        return 'def dropOne (a : List Nat) := match a with\n| [] => []\n' + code
    if key == 'instances':
        return f'def defaultOf (α : Type) {code} : α := default'
    if key == 'covered':
        return f'example (w : Wallet) (cost : Nat) {code} : ¬ (cost ≤ w.credit) := h'
    if key == 'goal-view':
        return ('set_option linter.unusedVariables false in\n'
                'example (n : Nat) (lo : 1 ≤ n) (hi : n < 8) : n < 8 := by\n'
                '  trace_state\n  ' + code)
    if key == 'split-goals':
        return 'example (P Q : Prop) (hp : P) (hq : Q) : P ∧ Q := by\n' + indent(code, '  ')
    if key == 'rewrite':
        return ('example (a b : Nat) (h : a = b) (ha : a < 9) : b < 9 := by\n'
                '  ' + code + '\n  exact ha')
    return as_command(code)


def inventory_example(key, code):
    if key == 'import':
        assert code == 'import Std'
        return '-- This import appears at the top of this file.'
    if key == 'let':
        return '#check (\n' + indent(code, '  ') + ')'
    if key == 'equality':
        return LESSONS['parameter']['code'] + '\n' + as_command(code)
    if key == 'hypothesis':
        return f'example {code} : n = 3 := h'
    if key == 'implies':
        return f'#check (fun (a b c : Nat) => {code})'
    if key in {'and', 'or', 'not', 'iff'}:
        return f'#check (fun (n : Nat) => {code})'
    if key == 'match':
        return 'def unwrap (item : Option Nat) : Nat :=\n' + indent(code, '  ')
    if key == 'wildcard':
        return 'def first (a : List Nat) : Option Nat := match a with\n| [] => none\n' + code
    if key == 'recursion':
        return 'def countItems (a : List Nat) : Nat := match a with\n| [] => 0\n' + code
    if key == 'field':
        return TERMS['structure'] + '\n' + f'#check (fun (p : Point) => {code})'
    if key == 'axiom':
        return TERMS['opaque'] + '\n' + code
    if key == 'if-proof':
        return f'example (P : Prop) [Decidable P] (h : P) : (if P then 1 else 0) = 1 := {code}'
    if key == 'goal':
        return 'example (n : Nat) (h : n = 2) : n = 2 := by\n  trace_state\n  exact h'
    if key == 'constructor':
        return 'example (P Q : Prop) (hp : P) (hq : Q) : P ∧ Q := by\n' + indent(code, '  ')
    return as_command(code)


def isolated_program():
    blocks = ['import Std', 'set_option autoImplicit false']
    seen = set()
    answers = 0
    for index, (key, lesson) in enumerate(LESSONS.items()):
        if WORLD_OF[key] in SEQUENTIAL:
            continue
        name = f'Lesson{index}'
        blocks.append(f'namespace {name}\n-- {key}')
        for prerequisite in DEPENDENCIES.get(key, []):
            assert prerequisite in seen, (key, prerequisite)
            blocks.append(LESSONS[prerequisite]['code'])
        seen.add(key)
        if key != 'goal-view':
            code = lesson['code'].removeprefix('import Std\n')
            for step in STEPS.get(key, []):
                marker = '\n  ' + step + '\n'
                assert code.count(marker) == 1, (key, marker)
                code = code.replace(marker, marker + '  trace_state\n')
            blocks.append(code)
        for ex in lesson['exercises']:
            if ex['kind'] == 'fill':
                fragments = [ex['template'].replace('___', a) for a in ex['accepted']]
            elif ex['kind'] == 'code-choice':
                fragments = [ex['options'][ex['correct']]['text']['en']]
            else:
                continue
            for fragment in fragments:
                blocks.append(in_context(key, fragment))
                answers += 1
        blocks.append(f'end {name}')
    for index, (key, code) in enumerate(TERMS.items()):
        name = f'Glossary{index}'
        blocks.extend([f'namespace {name}\n-- {key}', inventory_example(key, code), f'end {name}'])
    return '\n\n'.join(blocks) + '\n', answers


def sequential_program():
    """The companion with each accepted code answer directly after its lesson."""
    blocks, answers = [], 0
    for entry in course.COMPANION:
        blocks.append(entry)
        key = entry.partition('\n')[0].removeprefix('-- ')
        if WORLD_OF[key] not in SEQUENTIAL:
            continue
        for ex in LESSONS[key]['exercises']:
            if ex['kind'] == 'fill':
                fragments = [ex['template'].replace('___', a) for a in ex['accepted']]
            elif ex['kind'] == 'code-choice':
                fragments = [ex['options'][ex['correct']]['text']['en']]
            else:
                continue
            context = FRAGMENTS[f"{key}/{ex['id']}"]
            for fragment in fragments:
                blocks.append(context.replace('{{', '\0').replace('{}', fragment)
                              .replace('\0', '{').replace('}}', '}'))
                answers += 1
    assert answers == len(FRAGMENTS), 'Remove contexts of deleted exercises'
    proofs = (Path(__file__).parent / 'Answers.lean').read_text(encoding='utf-8')
    for line in proofs.splitlines():
        if line.startswith('-- lessons: '):
            assert set(line.split()[2:]) <= LESSONS.keys(), line
    return course.HEADER + '\n\n'.join(blocks) + '\n\n' + proofs + '\nend ReadingLean\n', answers


def refused(lean, directory):
    source = course.companion().removesuffix('end ReadingLean\n')
    first = source.count('\n') + 1
    path = directory / 'Refused.lean'
    path.write_text(source + '\n'.join(REFUSED) + '\nend ReadingLean\n', encoding='utf-8')
    p = subprocess.run([lean, '--json', str(path)], text=True, stdout=subprocess.PIPE)
    lines = {row['pos']['line'] - first for row in map(json.loads, p.stdout.splitlines())
             if row['severity'] == 'error'}
    assert lines == set(range(len(REFUSED))), lines


def run(lean, directory, filename, source, negative=False):
    path = directory / filename
    path.write_text(source, encoding='utf-8')
    p = subprocess.run([lean, '--json', '-DwarningAsError=true', str(path)],
                       text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    rows = [json.loads(line) for line in p.stdout.splitlines()]
    errors = [row for row in rows if row['severity'] == 'error']
    if negative:
        assert p.returncode != 0, 'Lean unexpectedly accepted the rejected examples'
        assert len(errors) == len(WRONG), (errors, p.stderr)
        for row in errors:
            line = row['pos']['line']
            assert 3 <= line < 3 + len(WRONG), row
            assert 'Type mismatch' in row['data'] and WRONG[line - 3][1] in row['data'], row
        assert len({row['pos']['line'] for row in errors}) == len(WRONG), errors
    elif p.returncode or errors:
        raise SystemExit(p.stderr + '\n'.join(
            f"{path}:{row['pos']['line']}: {row['data']}" for row in errors))
    return sorted(rows, key=lambda row: row['pos']['line'])


def check(lean, directory):
    version = subprocess.check_output([lean, '--version'], text=True).strip()
    print(version)
    assert 'version 4.36.0,' in version, 'Use the Lean Offline toolchain'
    isolated, answers = isolated_program()
    negative = 'import Std\n' + TERMS['opaque'] + '\n' + '\n'.join(code for code, _ in WRONG) + '\n'
    sequential, placed = sequential_program()
    with ThreadPoolExecutor(3) as pool:
        jobs = [pool.submit(run, lean, directory, 'Examples.lean', course.companion()),
                pool.submit(run, lean, directory, 'Isolated.lean', isolated),
                pool.submit(run, lean, directory, 'Rejected.lean', negative, negative=True),
                pool.submit(run, lean, directory, 'Sequential.lean', sequential),
                pool.submit(refused, lean, directory)]
    canonical, rows = [job.result() for job in jobs][:2]
    messages = {row['data'] for row in canonical}
    assert LESSONS['goal-view']['code'] in messages
    assert "'ReadingLean.copiedBound' depends on axioms: [lowFee]" in messages
    assert "'ReadingLean.sameClaim' depends on axioms: [propext]" in messages
    for key in ('bumpRule', 'spend_ok', 'spend_no', 'smallPaint'):
        assert f"'ReadingLean.{key}' does not depend on any axioms" in messages
    states = [r['data'] for r in rows if r['kind'] == 'trace']
    assert states == EXPECTED_STATES, states
    checked = len(LESSONS) - len(course.EXTERNAL)
    print(f'{checked} lessons, {answers + placed} completed examples, {len(TERMS)} Inventory entries, '
          f'{len(states)} proof states and {len(WRONG) + len(REFUSED)} expected rejections passed.')
    print('Not checked here, because they need other libraries: ' + ', '.join(course.EXTERNAL))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--lean', default='lean', help='path to the native Lean 4.36.0 executable')
    parser.add_argument('--out', type=Path, help='retain generated Lean files in this folder')
    args = parser.parse_args()
    if args.out:
        args.out.mkdir(parents=True, exist_ok=True)
        check(args.lean, args.out)
    else:
        with tempfile.TemporaryDirectory() as root:
            check(args.lean, Path(root))
