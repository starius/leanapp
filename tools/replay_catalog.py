#!/usr/bin/env python3
"""Replay every authored reference through the app's real proof-checking API.

Checks packed content with native Lean and no Lake/backend. Each world's first
level must also show goals for an empty proof and reject an invalid proof. A
revisit checks that the shared server still completes the first reference.
This verifies references, not Android/Wasm engine equivalence; use browser and
device tests for those runtimes.

  replay_catalog.py --content CONTENT_DIR --lean LEAN --game OWNER/REPO ...
                    --output RESULTS.json
"""
import argparse
import json
from pathlib import Path
import time

from check_level import SharedSession
from diff_check import level_inventory, level_meta, levels_of, reference_solution


def errors(result):
    return [d for step in result.get('steps', []) for d in step.get('diagnostics', [])
            if d.get('severity') == 1]


def replay(game, tree, lean, negative_every_level=False):
    directory = tree / game['dir']
    path = ':'.join(str(tree / p) for p in game['leanPath'])
    args = ['-D' + k + '=' + (str(v).lower() if isinstance(v, bool) else str(v))
            for k, v in game.get('options', {}).items()]
    session = SharedSession(directory, lean, path, str(directory), args)
    results, worlds, first, negative_levels = [], set(), None, 0
    try:
        for world, level in levels_of(directory):
            label = f'{world}/{level}'
            started = time.monotonic()
            meta = level_meta(directory, world, level)
            source = (directory / (meta['module'].replace('.', '/') + '.lean')).read_text()
            proof = reference_solution(source, meta['statementName'])
            if not proof:
                raise ValueError(f'{label}: no authored reference found')
            inventory = level_inventory(meta)
            if negative_every_level or world not in worlds:
                empty = session.check(world, level, [], inventory=inventory)
                if empty.get('completed') or not any(s.get('goals') for s in empty.get('steps', [])):
                    raise ValueError(f'{label}: empty proof did not leave goals')
                wrong = session.check(world, level, ['exact lean_offline_missing_name'], inventory=inventory)
                if wrong.get('completed') or not errors(wrong):
                    raise ValueError(f'{label}: invalid proof was not rejected')
                worlds.add(world)
                negative_levels += 1
            result = session.check(world, level, proof, inventory=inventory, hovers=True)
            ok = result.get('completed') is True and not errors(result)
            results.append({'level': label, 'completed': ok,
                            'seconds': round(time.monotonic() - started, 3),
                            **({'errors': errors(result)} if not ok else {})})
            print(f"{game['owner']}/{game['repo']} {label}: {'passed' if ok else 'FAILED'}", flush=True)
            if first is None:
                first = world, level, proof, inventory
        if first:
            world, level, proof, inventory = first
            revisit = session.check(world, level, proof, inventory=inventory)
            if not revisit.get('completed') or errors(revisit):
                raise ValueError('First reference failed after revisiting it')
    finally:
        session.close()
    return {'game': f"{game['owner']}/{game['repo']}", 'revision': game['revision'],
            'levels': results, 'world_negative_cases': len(worlds),
            'level_negative_cases': negative_levels,
            'revisit_passed': bool(first), 'passed': all(r['completed'] for r in results)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--content', type=Path, required=True)
    parser.add_argument('--lean', required=True)
    parser.add_argument('--game', action='append', default=[])
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--negative-every-level', action='store_true',
                        help='Check empty and invalid submissions at every level')
    args = parser.parse_args()
    catalog = json.loads((args.content / 'games.json').read_text())
    wanted = {g.lower() for g in args.game}
    selected = [g for g in catalog if not wanted or f"{g['owner']}/{g['repo']}".lower() in wanted]
    if not selected or (wanted and len(selected) != len(wanted)):
        parser.error('Unknown or empty game selection')
    report = {'engine': 'native', 'lean': args.lean, 'games': []}
    failed = False
    for game in selected:
        try:
            result = replay(game, args.content / 'tree', args.lean, args.negative_every_level)
        except Exception as error:
            result = {'game': f"{game['owner']}/{game['repo']}", 'passed': False, 'error': str(error)}
        report['games'].append(result)
        failed |= not result['passed']
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    return 1 if failed else 0


if __name__ == '__main__':
    raise SystemExit(main())
