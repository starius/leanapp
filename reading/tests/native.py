#!/usr/bin/env python3
"""Check the reader's teaching source, completed code and proof states in Lean.

Use --out to keep the generated Lean programs for inspection. Each lesson
is also checked in its own namespace with just its declared prerequisites.
The negative file must fail on the expected lines for the expected reasons.
"""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from textwrap import indent

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import course

LESSONS = {l['id']: l for c in course.CHAPTERS for l in c['lessons']}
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


def as_command(code):
    if code.startswith(('#', 'example ', 'def ', 'theorem ', 'structure ', 'inductive ',
                        'opaque ', 'axiom ', 'section\n', 'namespace ')):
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
    canonical = run(lean, directory, 'Examples.lean', course.companion())
    messages = {row['data'] for row in canonical}
    assert LESSONS['goal-view']['code'] in messages
    assert "'ReadingLean.copiedBound' depends on axioms: [lowFee]" in messages
    for key in ('bumpRule', 'spend_ok', 'spend_no'):
        assert f"'ReadingLean.{key}' does not depend on any axioms" in messages
    isolated, answers = isolated_program()
    rows = run(lean, directory, 'Isolated.lean', isolated)
    states = [r['data'] for r in rows if r['kind'] == 'trace']
    assert states == EXPECTED_STATES, states
    negative = 'import Std\n' + TERMS['opaque'] + '\n' + '\n'.join(code for code, _ in WRONG) + '\n'
    run(lean, directory, 'Rejected.lean', negative, negative=True)
    print(f'{len(LESSONS)} lessons, {answers} completed examples, {len(TERMS)} Inventory entries, '
          f'{len(states)} proof states and {len(WRONG)} expected rejections passed.')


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
