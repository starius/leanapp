#!/usr/bin/env python3
"""Extract real reference proofs for browser-catalog.mjs.

Default: one per game. --all-levels-game OWNER/REPO replays every level of that
game while retaining one case for every other catalog entry.
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
from diff_check import reference_solution, level_inventory

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('bundle', type=Path)
parser.add_argument('--all-levels-game', action='append', default=[])
args = parser.parse_args()
manifest = json.loads((args.bundle / 'runtime.json').read_text())
cases = []
full_games = {g.lower() for g in args.all_levels_game}
seen = set()
for game in manifest['games']:
    gid = f"{game['owner']}/{game['repo']}"
    seen.add(gid.lower())
    full = gid.lower() in full_games
    directory = args.bundle / 'content' / game['dir']
    data = json.loads((directory / '.lake/gamedata/game.json').read_text())
    for world in data['worlds']['nodes']:
        if not data['worldSize'].get(world, 0): continue
        for level in range(1, data['worldSize'][world] + 1) if full else [1]:
            meta = json.loads((directory / f'.lake/gamedata/level__{world}__{level}.json').read_text())
            if meta['module'] == '[anonymous]': continue
            source = (directory / (meta['module'].replace('.', '/') + '.lean')).read_text()
            proof = reference_solution(source, meta['statementName'])
            if not proof: raise ValueError(f"Missing reference: {game['repo']}/{world}/{level}")
            cases.append(dict(game=gid, world=world, level=level,
                              difficulty=2, inventory=level_inventory(meta), tactics=proof, hovers=True))
        if not full:
            break
    if not any(c['game'] == gid for c in cases):
        raise ValueError(f"No playable level: {game['repo']}")
if full_games - seen:
    raise ValueError(f'Unknown full-replay games: {full_games - seen}')
json.dump(cases, sys.stdout, ensure_ascii=False, indent=2)
print()
