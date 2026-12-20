#!/usr/bin/env python3
"""Check active English hints in packed Lean Offline courses and export browser cases.

Run from a repository checkout. The default covers the two opening tables,
two student-chosen binder names and two Bitcoin theorem applications. Use
--all-levels for every authored prefix as well. No proof or translation
is read from a generated walkthrough.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re

from check_level import SharedSession
from diff_check import level_inventory, level_meta, levels_of, reference_solution
from replay_catalog import errors


# A valid next step is sometimes a single command that splits several goals.
# Use exactly the same submission units as the app's other reference replays.
SAMPLES = {
    'leanoffline/gametheorygame': {
        ('Profiles', 1): None,
        ('Dominance', 1): ('intro c', 'intro opponent'),
    },
    'leanoffline/bitcoingame': {
        ('Bytes', 1): None,
        ('Bytes', 4): None,
        ('Bytes', 5): None,
        ('Lengths', 6): ('have h := read_compact a tail', 'have parsed := read_compact a tail'),
    },
}


def display(hint):
    """Apply the client variable substitution to the untranslated raw message."""
    mapping = dict(hint.get('varNames', []))
    text = re.sub(r'«\{(.*?)\}»', lambda m: mapping[m[1]], hint.get('rawText') or hint['text'])
    if text != hint['text']:
        raise ValueError(f'Unresolved or inconsistent binder in {text!r}')
    return text


def active_hints(steps):
    """The client renders the first active goal and suppresses repeated visible hints."""
    if not steps or not steps[-1].get('goals'):
        raise ValueError('Expected an unfinished goal')
    active = steps[-1]['goals'][0]
    previous = steps[-2]['goals'][0]['hints'] if len(steps) > 1 and steps[-2].get('goals') else []
    shown = {h['text'] for h in previous if not h['hidden']}
    visible = [display(h) for h in active['hints'] if not h['hidden'] and h['text'] not in shown]
    hidden = [display(h) for h in active['hints'] if h['hidden']]
    if len(visible) != 1 or len(hidden) < 2 or len(set(visible + hidden)) != len(visible + hidden):
        raise ValueError(f'Expected one fresh concept and distinct reasoning and command hints: {visible}, {hidden}')
    return visible, hidden


def replay_path(directory, session, game, world, number, rename=None):
    meta = level_meta(directory, world, number)
    inventory = level_inventory(meta)
    source = (directory / (meta['module'].replace('.', '/') + '.lean')).read_text()
    reference = reference_solution(source, meta['statementName'])
    if not reference:
        raise ValueError('Missing reference')
    row = dict(game=game, world=world, level=number, title=meta['title'], steps=[],
               source_sha256=hashlib.sha256(source.encode()).hexdigest())
    prefix = []
    for index, command in enumerate(reference):
        result = session.check(world, number, prefix, inventory=inventory)
        if result.get('completed') or errors(result):
            raise ValueError(f'Unexpected result after {prefix!r}: {errors(result)[:1]}')
        steps = result['steps']
        goals = steps[-1].get('goals', [])
        visible, hidden = active_hints(steps)
        suggested = re.findall(r'`([^`]+)`', hidden[-1])
        if len(suggested) != 1:
            raise ValueError(f'Expected one executable final suggestion, got {hidden[-1]!r}')
        entered = suggested[0]
        if rename and index == 0:
            if entered != rename[0]:
                raise ValueError(f'Expected {rename[0]!r} before renaming, got {entered!r}')
            entered = rename[1]
        elif not rename and entered != command:
            raise ValueError(f'Expected {command!r} after {prefix!r}, got {entered!r}')
        if rename and index == 1 and rename[1].split()[1] not in entered.split():
            raise ValueError(f'Suggestion lost the student-chosen name: {entered!r}')
        row['steps'].append(dict(visible=visible, hidden=hidden, entered=entered, goal_count=len(goals),
                                 goal=goals[0]['type'], raw_hints=goals[0]['hints']))
        prefix.append(entered)
    solved = session.check(world, number, prefix, inventory=inventory)
    if not solved.get('completed') or errors(solved):
        raise ValueError(f'The suggested commands did not solve this level: {prefix!r}')
    return row


def run(content, lean, all_levels):
    tree = content / 'tree'
    catalog = json.loads((content / 'games.json').read_text())
    games = {f"{g['owner']}/{g['repo']}".lower(): g for g in catalog}
    browser_cases, report = [], {}
    for game, samples in SAMPLES.items():
        config = games[game]
        directory = tree / config['dir']
        path = ':'.join(str(tree / p) for p in config['leanPath'])
        options = ['-D' + k + '=' + (str(v).lower() if isinstance(v, bool) else str(v))
                   for k, v in config.get('options', {}).items()]
        session = SharedSession(directory, lean, path, str(directory), options)
        counts = {}
        try:
            targets = list(levels_of(directory)) if all_levels else list(samples)
            for w, n in targets:
                try:
                    case = replay_path(directory, session, game, w, n)
                    counts[f'{w}/{n}'] = len(case['steps'])
                    if (w, n) in samples:
                        if samples[w, n]:
                            case = replay_path(directory, session, game, w, n, samples[w, n])
                        browser_cases.append(case)
                except Exception as exc:
                    raise ValueError(f'{game} {w}/{n}: {exc}') from exc
        finally:
            session.close()
        report[game] = dict(revision=config['revision'], levels=len(counts),
                            unfinished_prefixes=sum(counts.values()), by_level=counts)
        print(f'{game}: {len(counts)} reference paths, {sum(counts.values())} unfinished prefixes')
    if len(browser_cases) != sum(map(len, SAMPLES.values())):
        raise ValueError('One or more required sample levels were missing')
    return browser_cases, report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--content', type=Path, required=True)
    parser.add_argument('--lean', required=True)
    parser.add_argument('--cases', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True)
    parser.add_argument('--all-levels', action='store_true')
    args = parser.parse_args()
    cases, report = run(args.content.resolve(), args.lean, args.all_levels)
    for path, data in ((args.cases, cases), (args.report, report)):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n')


if __name__ == '__main__':
    main()
