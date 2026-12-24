"""Exercise selected partial proofs on a native Lean Offline content tree.

Run separately from tools/replay_catalog.py --negative-every-level. Requires
a Lean 4.36 binary and packed content with the offline Real Analysis patch.
"""
import argparse
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from check_level import SharedSession
from diff_check import level_inventory, level_meta, reference_solution
from replay_catalog import errors


# Stop before the indicated step. Rename student-introduced variables, then
# actually submit the next step recommended by the hidden hint.
PROBES = [
    ('RealAnalysisStory', 9, 1, {'a': 'point', 'ha': 'atPoint'}),
    ('RealAnalysisStory', 9, 4, {'y': 'next', 'hy': 'positive'}),
    ('Lecture15', 1, 2, {'N': 'cutoff'}),
    ('Lecture23', 2, 2, {'ε': 'tol', 'hε': 'tolPos'}),
    ('Lecture23', 3, 1, {'ε': 'tol', 'hε': 'tolPos'}),
    ('Lecture24', 3, 1, {'s₀': 'start', 'hs₀': 'member'}),
    ('Lecture24', 4, 2, {'ι': 'Index', 'xs': 'centres', 'rs': 'radii'}),
    ('Lecture25', 1, 5, {'ε': 'tol', 'hε': 'tolPos'}),
    ('Lecture25', 2, 1, {'S': 'negative'}),
]


def rename(text, names):
    for old, new in names.items():
        text = re.sub(r"(?<![\w'])" + re.escape(old) + r"(?![\w'])", new, text)
    return text


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--content', required=True, type=Path)
    parser.add_argument('--lean', required=True)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    games = json.loads((args.content / 'games.json').read_text())
    game = next(g for g in games if g['repo'].casefold() == 'realanalysisgame')
    tree = args.content.resolve() / 'tree'
    directory = tree / game['dir']
    path = ':'.join(str(tree / entry) for entry in game['leanPath'])
    opts = ['-D' + k + '=' + (str(v).lower() if isinstance(v, bool) else str(v))
            for k, v in game['options'].items()]
    session = SharedSession(directory, args.lean, path, str(directory), opts)
    results = []

    def exercise(world, number):
        meta = level_meta(directory, world, number)
        src = (directory / (meta['module'].replace('.', '/') + '.lean')).read_text()
        return reference_solution(src, meta['statementName']), level_inventory(meta)

    try:
        for world, number, length, substitutions in PROBES:
            proof, inventory = exercise(world, number)
            initial = session.check(world, number, [], inventory=inventory)
            hints = initial['steps'][-1]['goals'][0].get('hints', [])
            visible = any(not h['hidden'] for h in hints)
            hidden = any(h['hidden'] for h in hints)
            prefix = [rename(line, substitutions) for line in proof[:length]]
            expected = rename(proof[length], substitutions)
            partial = session.check(world, number, prefix, inventory=inventory)
            goals = partial['steps'][-1]['goals']
            offered = [h['text'] for h in goals[0].get('hints', []) if h['hidden']] if goals else []
            matched = any('`' + expected + '`' in h for h in offered)
            after = session.check(world, number, prefix + [expected], inventory=inventory)
            ok = (visible and hidden and not errors(initial) and not errors(partial)
                  and not partial['completed'] and matched and not errors(after))
            row = dict(world=world, level=number, steps=length, renamed=substitutions,
                       openingIdea=visible, openingOptionalHint=hidden, matched=matched,
                       nextStepAccepted=not errors(after), passed=ok)
            results.append(row)
            print(row, flush=True)
            if not ok:
                print(dict(partialErrors=errors(partial), expected=expected,
                           offered=offered, afterErrors=errors(after)), flush=True)

        # The two goals are upper-boundedness and minimality of the same L.
        # Recheck after closing the first branch, with the second still open.
        proof, inventory = exercise('Lecture24', 3)
        for length, count in [(7, 2), (8, 1)]:
            partial = session.check('Lecture24', 3, proof[:length], inventory=inventory)
            goals = partial['steps'][-1]['goals']
            ok = (not errors(partial) and not partial['completed'] and len(goals) == count)
            row = dict(world='Lecture24', level=3, steps=length, goals=len(goals), passed=ok)
            results.append(row)
            print(row, flush=True)
    finally:
        session.close()
    args.output.write_text(json.dumps(dict(engine='native', revision=game['revision'],
                                          checks=results), ensure_ascii=False, indent=2) + '\n')
    return int(not all(r['passed'] for r in results))


if __name__ == '__main__':
    raise SystemExit(main())
