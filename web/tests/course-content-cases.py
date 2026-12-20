#!/usr/bin/env python3
"""Derive authored-course UI expectations from shared sources and packed metadata.

course-content-cases.py CONTENT_DIRECTORY OUT.json
CONTENT_DIRECTORY is the result of `nix build .#content`.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'content'))
import i18n_po  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('content', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    config = json.loads((ROOT / 'content/games.json').read_text())
    packed = json.loads((args.content / 'games.json').read_text())
    byid = {f"{g['owner']}/{g['repo']}".lower(): g for g in packed}
    expectations = []
    for game in config['games']:
        if not game.get('local_source'):
            continue
        identity = f"{game['owner']}/{game['repo']}"
        built = byid[identity.lower()]
        if built['revision'] != game['commit']:
            parser.error(f'{identity}: packed content does not match the shared source pin')
        directory = args.content / 'tree' / built['dir']
        metadata = json.loads((directory / '.lake/gamedata/game.json').read_text())
        inventory = json.loads((directory / '.lake/gamedata/inventory.json').read_text())
        visible = [t for t in inventory['theorems'] if not t.get('hidden')]
        categories = sorted({t['category'] for t in visible})
        _, template = i18n_po.parse((args.content / 'templates' / identity.lower() / 'Game.pot').read_text())
        entry = dict(game=identity, title=metadata['title'], entries=len(template),
                     world_sizes=metadata['worldSize'], titles={}, categories={})
        for catalog in sorted((ROOT / 'content/i18n' / identity).glob('*/Game.po')):
            _, translations = i18n_po.parse(catalog.read_text())
            texts = i18n_po.to_json(translations)
            language = catalog.parent.name
            entry['titles'][language] = texts[metadata['title']]
            if language in ('ru', 'uk'):
                entry['categories'][language] = {name: texts[name] for name in categories if name in texts}
        if len(categories) == 1:
            frequencies = Counter(t['displayName'] for t in visible)
            entry['single_category_entry'] = next(t['displayName'] for t in visible
                                                   if frequencies[t['displayName']] == 1)
        expectations.append(entry)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(expectations, ensure_ascii=False, indent=2) + '\n')
    print(f'{len(expectations)} course expectations: {args.output.resolve()}')


if __name__ == '__main__':
    main()
