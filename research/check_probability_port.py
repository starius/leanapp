#!/usr/bin/env python3
"""Independent checks against pfaffelh/probability-game at a2d7427.

Point --source at the patched checkout after its native Lake build. With
--content, also read its packed games.json and test the actual proof API.
Use --variants-only to recheck renamed binders quickly after an edit.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from check_level import SharedSession
from diff_check import level_inventory, level_meta, levels_of, reference_solution
from replay_catalog import errors

REVISION = 'a2d7427fa50479c4537e157672bdca14cf921034'
# Stop before the target tactic, change names already bound by the student,
# and check both the suggested text and Lean's response to that suggestion.
RENAMED = [
    ('Discrete', 6, 1, {0: 'ext value'}, 'cases value'),
    ('Binomial', 5, 4, {0: "induction' n with steps previous"},
     'rw [add_right_comm, binomial_succ p steps, binomial_succ p (steps + m), ← previous]'),
    ('Binomial', 9, 3, {0: "induction' l with item tail ih"}, 'cases item'),
    ('Hypergeometric', 10, 11, {5: 'obtain ⟨item, ha, h⟩ := h'}, 'apply Finset.notMem_erase item S'),
    ('Hypergeometric', 13, 6, {5: 'obtain ⟨fresh, rest⟩ := hn'},
     'rw [card_isLeft_mem_cons fresh, ih rest, List.map_cons, List.count_cons]'),
    ('Hypergeometric', 15, 2, {1: 'obtain ⟨valid, rfl⟩ := hl'},
     'rw [card_isLeft_notMem, card_isLeft_mem (nodup_of_mem_nodupLists valid) b]'),
    ('Hypergeometric', 19, 4, {0: "induction' c with colour tail ih"}, 'cases colour'),
    ('Hypergeometric', 20, 2, {1: "intro c hc c' hc' distinct"}, 'exact disjoint_filter_eq distinct'),
]


def run_lean(source, file, code, expect_errors=False):
    file.write_text(code)
    result = subprocess.run(['lake', 'env', 'lean', '--json', str(file)], cwd=source,
                            text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    rows = [json.loads(line) for line in result.stdout.splitlines()]
    failures = [row for row in rows if row['severity'] == 'error']
    if bool(result.returncode) != expect_errors or bool(failures) != expect_errors:
        raise RuntimeError((result.stderr, failures[:3]))
    return rows


def check_models():
    """Recompute examples from the narratives using exact finite sums."""
    from fractions import Fraction
    from itertools import permutations, product
    from math import comb, prod

    def mass(probs, event):
        return sum(prod(p if x else 1 - p for x, p in zip(outcomes, probs))
                   for outcomes in product((False, True), repeat=len(probs)) if event(*outcomes))

    grid = [Fraction(i, 4) for i in range(5)]
    assert mass([grid[2]], lambda x: True) == 1
    assert grid[2] * grid[3] + (1 - grid[2]) * grid[1] == grid[2]
    for p in grid:
        assert mass([p], lambda x: x) == p
        assert mass([p], lambda x: int(x) == 0) == 1 - p
        assert mass([p, p], lambda x, y: x and y) == p**2
        assert mass([p, p], lambda x, y: not x and y) == (1 - p) * p
        assert mass([p, p], lambda x, y: not (x and y)) == 1 - p**2
        assert mass([p] * 3, lambda x, y, z: (not x or y) and z) == p * (p**2 + 1 - p)
        majority = mass([p] * 3, lambda *draws: sum(draws) >= 2)
        assert majority == 3 * p**2 * (1 - p) + p**3 == p**2 + 2 * p**2 * (1 - p)
        for q in grid:
            for k, target in enumerate(((1-p)*(1-q), p*(1-q)+(1-p)*q, p*q)):
                assert mass([p, q], lambda x, y: x + y == k) == target
        for n in (2, 4):
            for k in range(n + 1):
                assert mass([p] * n, lambda *draws: sum(draws) == k) == comb(n, k) * p**k * (1-p)**(n-k)
    # Distinct labels are sampled uniformly without replacement. Only compare
    # probabilities when the sample space is nonempty, including a zero draw.
    cases = 0
    for t, f in product(range(4), repeat=2):
        for n in range(t + f + 1):
            counts = Counter(sum(i < t for i in sample) for sample in permutations(range(t + f), n))
            for k in range(n + 1):
                observed = Fraction(counts[k], sum(counts.values()))
                assert observed == Fraction(comb(t, k) * comb(f, n - k), comb(t + f, n))
                cases += 1
    return dict(probability_grid=[str(p) for p in grid], ordered_urn_probabilities=cases)


def check_source(source, tmp):
    # The pinned project's own parser resolves each intended multiple-choice
    # gap. Compare its completed statement byte for byte with the new one.
    assert subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=source, text=True).strip() == REVISION
    sys.path.insert(0, str(source / 'tests'))
    import levels
    header = (source / 'Game/Levels/Bool/L01.lean').read_text().split('World "')[0]
    header = header.replace('import Game.Inventory', 'import Game.Rules')
    proofs = [header, 'namespace ProbabilityAudit']
    quizzes = [header]
    expected = {}
    signature_count = board_count = row_count = 0
    for module, records in levels.worlds().items():
        world = module.split('-')[-1]
        original = source / 'ProbGame/Worlds' / (module.split('.')[-1] + '.lean')
        heads = [line for line in original.read_text().splitlines() if levels.HEAD.match(line)]
        assert len(heads) == len(records)
        for n, (item, head) in enumerate(zip(records, heads), 1):
            body = (source / f'Game/Levels/{world}/L{n:02}.lean').read_text()
            signature, proof = body.split('Statement ', 1)[1].split(' := by\n', 1)
            if item['kind'] == 'quiz':
                for j, candidate in enumerate(item['statements'], 1):
                    quizzes.append(f"example {candidate} := by {item['tactic']}")
                    expected[len('\n'.join(quizzes).splitlines())] = j in item['answer']
            else:
                assert signature == item['proof'], (world, n)
                signature_count += 1
            # Import the proved rules alone. In particular, no completed
            # GameServer level, placeholder or game-level assumption is used.
            name = f'audit_{world}_{n}'
            proof = proof.split('\nConclusion ', 1)[0]
            proofs.append(f'theorem {name} {signature} := by')
            proofs.extend(line for line in proof.splitlines() if line.strip() and
                          not line.strip().startswith('Hint '))
            proofs.append('#print axioms ' + name)
            if item['kind'] == 'circuit' or item['board']:
                board_count += 1
            if item['kind'] == 'circuit' and world == 'Bool':
                shape = levels.attr(head, 'shape') or '(x || y) && !(x && y)'
                rows = [line for line in body.splitlines() if line.startswith(('| `false`', '| `true`'))]
                table = levels.attr(head, 'table')
                assert len(table) == len(rows)
                for i, row in enumerate(rows):
                    tokens = re.findall(r'`(true|false)`', row)
                    values = ''.join('1' if v == 'true' else '0' for v in tokens)
                    assert values == format(i, '02b' if len(rows) == 4 else '01b') + table[i]
                    expression = shape.replace('x', tokens[0]).replace('y', tokens[1])
                    proofs.append(f'example : ({expression}) = {tokens[-1]} := by rfl')
                    row_count += 1
    proofs.append('end ProbabilityAudit')
    rows = run_lean(source, tmp / 'Independent.lean', '\n'.join(proofs))
    counts = Counter()
    for row in rows:
        message = row['data']
        if not message.startswith("'ProbabilityAudit.audit_"):
            continue
        if 'does not depend on any axioms' in message:
            counts['none'] += 1
        else:
            deps = message.split('depends on axioms: [')[1].rstrip(']').split(', ')
            assert set(deps) <= {'propext', 'Classical.choice', 'Quot.sound'}, message
            counts[', '.join(deps)] += 1
    assert sum(counts.values()) == 121
    quiz_rows = run_lean(source, tmp / 'Quizzes.lean', '\n'.join(quizzes), expect_errors=True)
    failed = {r['pos']['line'] for r in quiz_rows if r['severity'] == 'error'}
    assert failed == {i for i in expected if not expected[i]}
    return dict(models=check_models(), axioms=counts, original_signatures=signature_count,
                boards=board_count, boolean_rows=row_count,
                quiz_options=len(expected), quiz_successes=sum(expected.values()),
                lint_warnings=[r['data'].splitlines()[0] for r in rows if r['severity'] == 'warning'])


def check_api(pack, lean, variants_only):
    catalog = json.loads((pack / 'games.json').read_text())
    game = next(g for g in catalog if (g['owner'], g['repo']) == ('pfaffelh', 'probability-game'))
    assert game['revision'] == REVISION
    tree = pack / 'tree'
    directory = tree / game['dir']
    path = ':'.join(str(tree / entry) for entry in game['leanPath'])
    opts = ['-D' + k + '=' + (str(v).lower() if isinstance(v, bool) else str(v))
            for k, v in game['options'].items()]
    session = SharedSession(directory, str(lean), path, str(directory), opts)

    def exercise(world, level):
        meta = level_meta(directory, world, level)
        src = (directory / (meta['module'].replace('.', '/') + '.lean')).read_text()
        return reference_solution(src, meta['statementName']), level_inventory(meta)

    checks, mismatches = [], []
    totals = Counter()
    try:
        for w, n, length, substitutions, expected in RENAMED:
            proof, inv = exercise(w, n)
            prefix = proof[:length]
            for i, line in substitutions.items():
                prefix[i] = line
            result = session.check(w, n, prefix, inventory=inv)
            assert not errors(result) and not result['completed'], (w, n, errors(result))
            hints = result['steps'][-1]['goals'][0]['hints']
            actual = [h['text'] for h in hints if h['hidden']]
            after = session.check(w, n, prefix + [expected], inventory=inv)
            assert not errors(after), (w, n, expected, errors(after))
            checks.append(dict(world=w, level=n, partial=prefix, expected=expected, actual=actual,
                               matched=any('`' + expected + '`' in h for h in actual)))
        if not variants_only:
            for w, n in levels_of(directory):
                proof, inv = exercise(w, n)
                result = session.check(w, n, proof, inventory=inv)
                assert not errors(result) and result['completed'], (w, n, errors(result))
                steps = result['steps'][:-1]
                assert len(steps) == len(proof)
                totals['levels'] += 1
                for i, (step, tactic) in enumerate(zip(steps, proof)):
                    goals = step['goals']
                    totals['steps'] += 1
                    totals['multiple_goals'] += int(len(goals) > 1)
                    hints = goals[0].get('hints', [])
                    if not (any(not h['hidden'] for h in hints) and
                            any(h['hidden'] and '`' + tactic + '`' in h['text'] for h in hints)):
                        mismatches.append(dict(world=w, level=n, step=i, tactic=tactic,
                                               hints=[h['text'] for h in hints]))
    finally:
        session.close()
    return dict(renamed=checks, totals=totals, mismatches=mismatches)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path)
    parser.add_argument('--content', type=Path)
    parser.add_argument('--lean', type=Path, default=ROOT / 'build/web-lean-host/bin/lean')
    parser.add_argument('--variants-only', action='store_true')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    if not (args.source or args.content):
        parser.error('supply --source, --content or both')
    report = {}
    if args.source:
        with TemporaryDirectory() as folder:
            report['source'] = check_source(args.source.resolve(), Path(folder))
    if args.content:
        report['api'] = check_api(args.content.resolve(), args.lean.resolve(), args.variants_only)
    rendered = json.dumps(report, ensure_ascii=False, indent=2)
    print(rendered)
    if args.output:
        args.output.write_text(rendered + '\n')
    if args.content and (report['api']['mismatches'] or not all(s['matched'] for s in report['api']['renamed'])):
        raise SystemExit(1)
