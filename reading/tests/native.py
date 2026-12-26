#!/usr/bin/env python3
"""Check the reader's teaching source, completed code and proof states in Lean.

Use --out to keep the generated Lean programs for inspection. Lessons of the
first and the optional world are also checked in their own namespace with just
their declared prerequisites. The other worlds build on each other, so their
accepted answers are checked at their place in the companion. Answers.lean
proves the statements graded there. Rejected examples must fail on the
expected lines. Excerpts for other libraries are only listed here; see
README.md for their separate check.

What the app's console runs for each excerpt (console_code.py) is checked as a
program of its own. The one that imports Mathlib needs --library: the folders
of the packages, separated by colons.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import course
from console_code import (FRAGMENTS, LESSONS, SEQUENTIAL, TERMS, UNAVAILABLE, WORLD_OF, add_code,
                          in_context, inventory_example, placed)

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
            for fragment in fragments:
                blocks.append(placed(key, ex['id'], fragment))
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


def console_programs():
    """{name: program}, as the console puts them together from course.json"""
    data = course.build()
    add_code(data)
    programs = {}

    def add(name, row, field='run', excerpt=''):
        if field in row:
            code = row[field]
            programs[name] = '\n\n'.join([
                code.get('header', ''), *(data['setups'][key] for key in code['needs']),
                code.get('code', excerpt)]).lstrip('\n') + '\n'

    for chapter in data['chapters']:
        for lesson in chapter['lessons']:
            assert ('run' in lesson) == (lesson['id'] not in UNAVAILABLE), lesson['id']
            add(lesson['id'], lesson, excerpt=lesson['code'])
            add(lesson['id'] + '-proof', lesson, 'runProof')
            for ex in lesson['exercises']:
                assert ('run' in ex) == (ex['kind'] in ('fill', 'code-choice')), ex['id']
                add(f"{lesson['id']}-{ex['id']}", ex)
    for entry in data['inventory']:
        add('term-' + entry['id'], entry, excerpt=entry['example'])
    return programs


def console(lean, directory, library, jobs):
    folder = directory / 'console'
    folder.mkdir(exist_ok=True)
    programs = console_programs()
    skipped = [name for name, code in programs.items() if 'import Mathlib' in code and not library]

    def check_one(item):
        name, code = item
        path = folder / f'{name}.lean'
        path.write_text(code, encoding='utf-8')
        env = {**os.environ, 'LEAN_PATH': library} if 'import Mathlib' in code else None
        p = subprocess.run([lean, '--json', str(path)], text=True, stdout=subprocess.PIPE, env=env)
        rows = [json.loads(line) for line in p.stdout.splitlines()]
        return [f"{path}:{r['pos']['line']}: {r['data']}" for r in rows if r['severity'] == 'error'] or (
            [f'{path}: exit code {p.returncode}'] if p.returncode else [])

    with ThreadPoolExecutor(jobs) as pool:
        errors = sum(pool.map(check_one, [i for i in programs.items() if i[0] not in skipped]), [])
    if errors:
        raise SystemExit('\n'.join(errors))
    print(f'{len(programs) - len(skipped)} programs for the console passed.'
          + (f' Not checked without --library: {", ".join(skipped)}' if skipped else ''))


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
    parser.add_argument('--library', default='', help='package folders with Mathlib, for the console')
    parser.add_argument('--jobs', type=int, default=min(8, os.cpu_count() or 1))
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as root:
        out = args.out or Path(root)
        out.mkdir(parents=True, exist_ok=True)
        check(args.lean, out)
        console(args.lean, out, args.library, args.jobs)
