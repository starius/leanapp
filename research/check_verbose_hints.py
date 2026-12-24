#!/usr/bin/env python3
"""Check the Verbose Lean port with native Lean and export browser cases.

Pass --content a packed or merged content tree and --lean a Lean 4.36
executable. Feed the --cases output to web/tests/browser-course-hints.mjs.
The course intentionally has steps with no authored hints. An introduction
or the goal-aware help command may provide the guidance on those steps.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from check_level import SharedSession
from course_hint_cases import display
from diff_check import level_inventory, level_meta, reference_solution
from replay_catalog import errors

GAME = 'emilyriehl/verbosereintroductiontoproofs'
REVISION = 'f2147dee31b151c68b98d41bcad3ba01c4ab04ac'
SAMPLES = [
    ('FunctionWorld', 1, {'x': 'z'}),
    ('ConjunctionWorld', 1, {}),
    ('FunctionWorld', 6, {'b': 'y'}),
    ('DependentWorld', 6, {}),
]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check_path(session, directory, title, world, level, names):
    meta = level_meta(directory, world, level)
    inventory = level_inventory(meta)
    source = (directory / (meta['module'].replace('.', '/') + '.lean')).read_text()
    proof = reference_solution(source, meta['statementName'])
    require(proof, f'No reference for {world}/{level}')
    for old, new in names.items():
        proof = [re.sub(r"(?<![\w'])" + re.escape(old) + r"(?![\w'])", new, line)
                 for line in proof]
    row = dict(game=GAME, world=world, level=level, title=meta['title'],
               catalog_title=title, steps=[], source_sha256=hashlib.sha256(source.encode()).hexdigest())
    previous = set()
    for index, command in enumerate(proof):
        result = session.check(world, level, proof[:index], inventory=inventory)
        goals = result['steps'][-1]['goals']
        require(goals and not result['completed'] and not errors(result),
                (world, level, index, errors(result)))
        hints = goals[0].get('hints', [])
        visible = [display(h) for h in hints if not h['hidden'] and h['text'] not in previous]
        hidden = [display(h) for h in hints if h['hidden']]
        previous = {h['text'] for h in hints if not h['hidden']}
        if world == 'FunctionWorld' and index + 1 == len(proof):
            require(any('`' + command + '`' in text for text in hidden),
                    f'The hint lost the chosen name in {command!r}')
        if world == 'FunctionWorld' and level == 6 and index == 2:
            require(visible and [g['type'] for g in goals] == ['A', 'B'], 'Unexpected argument order')
        if world == 'ConjunctionWorld' and index in (1, 2):
            require(hidden and len(goals) == 3 - index and
                    any('`' + command + '`' in text for text in hidden),
                    f'Unexpected conjunction branch at step {index}')
        row['steps'].append(dict(visible=visible, hidden=hidden, entered=command,
                                 goal_count=len(goals), goal=goals[0]['type'], raw_hints=hints))
    result = session.check(world, level, proof, inventory=inventory)
    require(result['completed'] and not errors(result), (world, level, errors(result)))
    return row


def check_commands(session, directory):
    def run(world, level, proof):
        inventory = level_inventory(level_meta(directory, world, level))
        return session.check(world, level, proof, inventory=inventory)

    for command in ['xyzzy', "Let's use an assumption.", 'exact lean_offline_missing_name']:
        result = run('TypeWorld', 1, [command])
        require(not result['completed'] and errors(result), f'Unexpectedly accepted {command}')
    result = run('TypeWorld', 1, ['help'])
    require(not errors(result) and not result['completed'] and any(
        "Let's use a" in d['message'] for d in result['steps'][-1]['diagnostics']),
        'Opening help suggestion is missing')
    prefix = ['Fix n : ℕ', "Let's first prove that n + 0 = n"]
    wrong = run('NaturalNumbersWorld', 7, prefix + ['We conclude by add_zero n'])
    right = run('NaturalNumbersWorld', 7, prefix + ['We conclude by Nat.add_zero n'])
    require(errors(wrong) and not errors(right) and right['steps'][-1]['goals'],
            'Wrong unlock or unexpected result for Nat.add_zero')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--content', type=Path, required=True)
    parser.add_argument('--lean', required=True)
    parser.add_argument('--cases', type=Path, required=True)
    args = parser.parse_args()
    games = json.loads((args.content / 'games.json').read_text())
    game = next(g for g in games if f"{g['owner']}/{g['repo']}".lower() == GAME)
    require(game['revision'] == REVISION, 'Review these cases before changing the pinned game')
    tree = args.content.resolve() / 'tree'
    directory = tree / game['dir']
    path = ':'.join(str(tree / p) for p in game['leanPath'])
    options = ['-D' + k + '=' + (str(v).lower() if isinstance(v, bool) else str(v))
               for k, v in game.get('options', {}).items()]
    session = SharedSession(directory, args.lean, path, str(directory), options)
    try:
        check_commands(session, directory)
        cases = []
        for world, level, names in SAMPLES:
            case = check_path(session, directory, game['title'], world, level, names)
            print(world, level, len(case['steps']), 'steps passed', flush=True)
            cases.append(case)
    finally:
        session.close()
    args.cases.parent.mkdir(parents=True, exist_ok=True)
    args.cases.write_text(json.dumps(cases, ensure_ascii=False, indent=2) + '\n')


if __name__ == '__main__':
    main()
