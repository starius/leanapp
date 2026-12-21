#!/usr/bin/env python3
"""Collect license texts for a browser distribution from its local build sources."""
import argparse
import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'credits'))
from licenses import Notices, license_files, npm_packages

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--client', type=Path, required=True)
parser.add_argument('--engine-build', type=Path, required=True)
parser.add_argument('--games-src', type=Path, required=True)
parser.add_argument('--games-config', type=Path,
                    default=Path(__file__).resolve().parents[1] / 'content/games.json')
parser.add_argument('--emscripten', type=Path, required=True, help='Emscripten source/SDK directory containing LICENSE')
parser.add_argument('--out', type=Path, required=True)
a = parser.parse_args()
root = Path(__file__).resolve().parents[1]
notices = Notices()
entries = []
def tree(name, directory, url='', license=''):
    files = license_files(directory)
    if not files: parser.error(f'Missing license texts for {name}: {directory}')
    for f in files: notices.add(name, f.read_text(errors='replace'))
    entries.append({'name': name, 'url': url, 'license': license})

tree('Lean Offline', root, 'https://github.com/starius/leanapp', 'MIT')
tree('lean4game', a.client, 'https://github.com/leanprover-community/lean4game', 'GPL-3.0')
for f in sorted((a.client / 'client/src/assets/fonts').glob('LICENSE*')):
    notices.add(f'Font {f.name}', f.read_text())
tree('Lean 4.36.0', a.engine_build / 'lean4', 'https://github.com/leanprover/lean4', 'Apache-2.0')
tree('GMP 6.3.0', a.engine_build / 'gmp-6.3.0', 'https://gmplib.org', 'LGPL-3.0-or-later OR GPL-2.0-or-later')
tree('Emscripten and its runtime', a.emscripten, 'https://emscripten.org', 'MIT and others')
for f in sorted((a.emscripten / 'system/lib').rglob('*')):
    if f.is_file() and f.name.upper().startswith(('LICENSE', 'COPYING', 'COPYRIGHT', 'NOTICE')):
        notices.add('Emscripten runtime: ' + str(f.relative_to(a.emscripten)), f.read_text(errors='replace'))
for directory in sorted((a.engine_build / 'stage').glob('**/libuv/src/libuv')):
    tree('libuv', directory, 'https://github.com/libuv/libuv', 'MIT')
for game in json.loads(a.games_config.read_text())['games']:
    candidates = [a.games_src / f"{game['owner']}__{game['repo']}",
                  a.games_src / f"{game['repo']}-{game['commit'][:12]}"]
    directory = next((p for p in candidates if p.is_dir()), None)
    if directory is None: continue  # e.g. the deliberately smaller web-nng4 build
    workspace = directory / game.get('source_dir', '.')
    if not (workspace / 'lake-manifest.json').is_file():
        parser.error(f'Missing game manifest: {workspace}')
    tree(f"{game['owner']}/{game['repo']}", directory, game['url'], game['credits']['license'])
    for dependency in sorted((workspace / '.lake/packages').iterdir()):
        if dependency.is_dir() and license_files(dependency): tree(dependency.name, dependency)
# licenses that ask for an attribution instead of their text (CC BY: Robo's illustrations, which
# the client and some games show)
for c in json.loads((root / 'credits/components.json').read_text())['components']:
    if c.get('attribution'):
        notices.add(c['name'], c['attribution'])
        entries.append({'name': c['name'], 'url': c['url'], 'license': c['license'], 'authors': c['authors']})
for name, version, _, _ in npm_packages(a.client / 'package-lock.json'):
    directory = a.client / 'node_modules' / name
    if not directory.is_dir(): continue  # npm omits platform-specific optional dependencies.
    files = license_files(directory)
    pkg = json.loads((directory / 'package.json').read_text())
    if not files: notices.no_file.append(f"{name}@{version} ({pkg.get('license', 'unspecified')})")
    for f in files: notices.add(f'{name}@{version}', f.read_text(errors='replace'))
    entries.append({'name': name, 'version': version, 'url': pkg.get('homepage', ''), 'license': pkg.get('license', '')})
a.out.mkdir(parents=True, exist_ok=True)
(a.out / 'notices.txt').write_text(notices.render('Lean Offline browser distribution. See the source repository for build and relinking instructions.'))
(a.out / 'credits.json').write_text(json.dumps({'groups': [{'id': 'engine', 'entries': entries}]}, ensure_ascii=False, indent=1))
