#!/usr/bin/env python3
"""Extract one real reference proof per bundled game for browser-catalog.mjs."""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
from diff_check import reference_solution, level_inventory

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('bundle', type=Path)
args = parser.parse_args()
manifest = json.loads((args.bundle / 'runtime.json').read_text())
cases = []
for game in manifest['games']:
    directory = args.bundle / 'content' / game['dir']
    data = json.loads((directory / '.lake/gamedata/game.json').read_text())
    for world in data['worlds']['nodes']:
        if not data['worldSize'].get(world, 0): continue
        level = 1
        meta = json.loads((directory / f'.lake/gamedata/level__{world}__{level}.json').read_text())
        if meta['module'] == '[anonymous]': continue
        source = (directory / (meta['module'].replace('.', '/') + '.lean')).read_text()
        proof = reference_solution(source, meta['statementName'])
        if not proof: raise ValueError(f"Missing reference: {game['repo']}/{world}/{level}")
        cases.append(dict(game=f"{game['owner']}/{game['repo']}", world=world, level=level,
                          difficulty=2, inventory=level_inventory(meta), tactics=proof, hovers=True))
        break
    else: raise ValueError(f"No playable level: {game['repo']}")
json.dump(cases, sys.stdout, ensure_ascii=False, indent=2)
print()
