#!/usr/bin/env python3
"""Collect license texts for a browser distribution from its local build sources.

notices.txt is LICENSES.md, after a note on what the browser bundle has instead of the APK's
native and Android parts, followed by the license texts of every part (as the APK's
credits/make_credits.py writes it). credits.json lists the parts by the groups of
credits/components.json, with that table's names, links, licenses and authors where it has an
entry for the part; web/package.py adds the games. With --ios-sources instead of --engine-build and
--emscripten: for the iPhone version, from what its engine is compiled from. With --docgen (a bundle with the offline
documentation), doc-gen4 and MathJax are among the parts.
"""
import argparse
import json
import sys
import tarfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'credits'))
from licenses import Notices, license_files, npm_installations, npm_packages

BROWSER_NOTE = '''Lean Offline browser distribution

The browser bundle has the client, the console, the games and their libraries of the APK
described below, and Lean compiled to WebAssembly with Emscripten (with GMP and libuv) instead
of the APK's native libraries; it has no Android libraries. See the source repository for build
and relinking instructions.
'''

IOS_NOTE = '''Lean Offline for iPhone

The app has the client, the console, the games and their libraries of the APK described below, and
Lean compiled for iOS into the app itself, with mini-gmp (part of GMP) and XZ Embedded instead of
the APK's native libraries; it has no Android libraries. See ios/README.md in the source
repository for building it, also with a changed mini-gmp.
'''

parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
parser.add_argument('--client', type=Path, required=True)
parser.add_argument('--engine-build', type=Path)
parser.add_argument('--games-src', type=Path, required=True)
parser.add_argument('--games-config', type=Path,
                    default=Path(__file__).resolve().parents[1] / 'content/games.json')
parser.add_argument('--ios-sources', type=Path, help='nix/ios-engine-sources.nix')
parser.add_argument('--emscripten', type=Path, help='Emscripten source/SDK directory containing LICENSE')
parser.add_argument('--docgen', type=Path,
                    help='directory with doc-gen4 (its source) and mathjax-VERSION.tgz, for a bundle with the documentation')
parser.add_argument('--out', type=Path, required=True)
a = parser.parse_args()
if bool(a.ios_sources) == bool(a.engine_build and a.emscripten):
    parser.error('either --ios-sources or both --engine-build and --emscripten')
root = Path(__file__).resolve().parents[1]
table = json.loads((root / 'credits/components.json').read_text())
comps = {c['id']: c for c in table['components']}
by_key = {(k, c[k]): c for c in comps.values() for k in ('lake', 'npm', 'font') if k in c}
notices = Notices()
groups = {}  # group id: {entry name: entry}


def credit(group, entry):
    groups.setdefault(group, {}).setdefault(entry['name'], entry)


def component(c, version=None):
    """A part with an entry of credits/components.json: in that entry's group, as it names it"""
    e = {k: c[k] for k in ('name', 'url', 'license', 'authors')}
    if version:
        e['version'] = version
    credit(c['group'], e)


def tree(name, directory, url='', license='', comp=None, version=None, group='engine', listed=True):
    files = license_files(directory)
    if not files: parser.error(f'Missing license texts for {name}: {directory}')
    for f in files: notices.add(name, f.read_text(errors='replace'))
    if comp is not None:
        component(comp, version)
    elif listed:
        credit(group, {'name': name, 'url': url, 'license': license})


# LICENSE, not LICENSES.md (which heads the notices)
notices.add('Lean Offline', (root / 'LICENSE').read_text())
component(comps['app'])
tree('lean4game', a.client, comp=comps['lean4game'])
for f in sorted((a.client / 'client/src/assets/fonts').glob('LICENSE*')):
    notices.add(f'Font {f.name}', f.read_text())
    if c := by_key.get(('font', f.name.removeprefix('LICENSE-'))):
        component(c)
if a.ios_sources:
    tree('Lean 4.36.0', a.ios_sources / 'lean-c', comp=comps['lean'], version='4.36.0')
    tree('mini-gmp (GMP 6.3.0)', a.ios_sources / 'mini-gmp', comp=comps['gmp'], version='6.3.0')
    tree('XZ Embedded', a.ios_sources / 'xz', 'https://github.com/tukaani-project/xz-embedded', '0BSD')
else:
    tree('Lean 4.36.0', a.engine_build / 'lean4', comp=comps['lean'], version='4.36.0')
    tree('GMP 6.3.0', a.engine_build / 'gmp-6.3.0', comp=comps['gmp'], version='6.3.0')
    tree('Emscripten and its runtime', a.emscripten, 'https://emscripten.org', 'MIT and others')
    for f in sorted((a.emscripten / 'system/lib').rglob('*')):
        if f.is_file() and f.name.upper().startswith(('LICENSE', 'COPYING', 'COPYRIGHT', 'NOTICE')):
            notices.add('Emscripten runtime: ' + str(f.relative_to(a.emscripten)), f.read_text(errors='replace'))
    for directory in sorted((a.engine_build / 'stage').glob('**/libuv/src/libuv')):
        tree('libuv', directory, comp=comps['libuv'])
for game in json.loads(a.games_config.read_text())['games']:
    candidates = [a.games_src / f"{game['owner']}__{game['repo']}",
                  a.games_src / f"{game['repo']}-{game['commit'][:12]}"]
    directory = next((p for p in candidates if p.is_dir()), None)
    if directory is None: continue  # e.g. the deliberately smaller web-nng4 build
    workspace = directory / game.get('source_dir', '.')
    if not (workspace / 'lake-manifest.json').is_file():
        parser.error(f'Missing game manifest: {workspace}')
    # the games' credits come from content/games.json (web/package.py)
    tree(f"{game['owner']}/{game['repo']}", directory, listed=False)
    for dependency in sorted((workspace / '.lake/packages').iterdir()):
        if not dependency.is_dir():
            continue
        # as the APK's credits: a Lake package has an entry, or only builds the content (its
        # notice, as its source is distributed, but no entry on the About page)
        comp = by_key.get(('lake', dependency.name))
        if comp is None and dependency.name not in table['buildOnly']:
            parser.error(f'Lake package {dependency.name}: neither an entry of credits/components.json '
                         'nor buildOnly')
        tree(dependency.name, dependency, comp=comp, listed=False)
# licenses that ask for an attribution instead of their text (CC BY: Robo's illustrations, which
# the client and some games show)
for c in comps.values():
    if c.get('attribution'):
        notices.add(c['name'], c['attribution'])
        component(c)
# the offline documentation, when the bundle has it
if a.docgen:
    tree('doc-gen4', a.docgen / 'doc-gen4', comp=comps['doc-gen4'])
    tarballs = sorted(a.docgen.glob('mathjax-*.tgz'))
    if len(tarballs) != 1: parser.error(f'Expected one mathjax-VERSION.tgz in {a.docgen}: {tarballs}')
    with tarfile.open(tarballs[0]) as t:
        notices.add('MathJax', t.extractfile('package/LICENSE').read().decode())
    component(comps['mathjax'], tarballs[0].name.removeprefix('mathjax-').removesuffix('.tgz'))
npm = {}
installed = npm_installations(a.client / 'package-lock.json')
for name, version, _, _ in npm_packages(a.client / 'package-lock.json'):
    # each version from its own installation (a nested one too), with its own license
    directory = a.client / installed[(name, version)]
    if not directory.is_dir(): continue  # npm omits platform-specific optional dependencies.
    files = license_files(directory)
    pkg = json.loads((directory / 'package.json').read_text())
    if not files: notices.no_file.append(f"{name}@{version} ({pkg.get('license', 'unspecified')})")
    for f in files: notices.add(f'{name}@{version}', f.read_text(errors='replace'))
    npm[f'{name}@{version}'] = {'name': name, 'version': version, 'url': pkg.get('homepage', ''), 'license': pkg.get('license', '')}
    if c := by_key.get(('npm', name)):
        component(c, version)
groups['npm'] = npm
order = [g for g in table['groups'] if g != 'games']  # web/package.py adds the games
order += sorted(set(groups) - set(order))
a.out.mkdir(parents=True, exist_ok=True)
note = IOS_NOTE if a.ios_sources else BROWSER_NOTE
if not a.docgen: note += 'This bundle has no offline documentation (doc-gen4, MathJax).\n'
(a.out / 'notices.txt').write_text(notices.render(note + '\n' + (root / 'LICENSES.md').read_text()))
(a.out / 'credits.json').write_text(json.dumps(
    {'groups': [{'id': g, 'entries': list(groups[g].values())} for g in order if groups.get(g)]},
    ensure_ascii=False, indent=1))
