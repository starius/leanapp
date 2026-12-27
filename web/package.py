#!/usr/bin/env python3
"""Assemble a static directory with the desktop client, wasm64 Lean and game libraries.

With --bundles instead of --engine: the pages of the iPhone version (ios/), where the app runs Lean
and has the libraries as the APK's bundles.
"""
import argparse
import gzip
import hashlib
import json
import re
import shutil
import stat
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
# The APK's rule for the console's packages, so that both consoles import the same libraries.
sys.path.insert(0, str(HERE.parent / 'content'))
from console_path import console_lean_path  # noqa: E402
import console_levels  # noqa: E402
PACK_SIZE = 24 * 1024 * 1024

def copy_tree(source, target, **kwargs):
    """Copy static inputs, making the copies editable even when inputs are in /nix/store."""
    shutil.copytree(source, target, **kwargs)
    for path in [target, *target.rglob('*')]:
        path.chmod(path.stat().st_mode | stat.S_IWUSR)

def packs_for(root, paths, out, prefix, compression=6, index=None):
    packs, chunk, size = [], [], 0
    def flush():
        nonlocal chunk, size
        if not chunk: return
        name = f'packs/{prefix}-{len(packs):03}.pack.gz'
        entries, offset = [], 0
        with (out / name).open('wb') as raw:
            with gzip.GzipFile(fileobj=raw, mode='wb', mtime=0, compresslevel=compression) as stream:
                for path in chunk:
                    relative = path.relative_to(root).as_posix().encode()
                    data = path.read_bytes()
                    stream.write(struct.pack('<II', len(relative), len(data)))
                    stream.write(relative); stream.write(data)
                    offset += 8 + len(relative)
                    entries.append((relative.decode(), offset, len(data)))
                    offset += len(data)
        if index is not None:
            with (out / name).open('rb') as packed:
                digest = hashlib.file_digest(packed, 'sha256').hexdigest()
            index['packs'][name] = {'sha256': digest, 'size': offset}
            for path, start, length in entries:
                index['files'][path] = [name, start, length]
        packs.append(name)
        chunk, size = [], 0
    for path in paths:
        if size + path.stat().st_size > PACK_SIZE: flush()
        chunk.append(path); size += path.stat().st_size
    flush()
    return packs

def content_version(out):
    """A digest of the files that the runtime fetches by unversioned names (levels, sources, images,
    credits, docs index), which it adds to their URLs: a host's HTTP cache cannot mix releases."""
    digest = hashlib.sha256()
    paths = [p for p in (out / 'content').rglob('*') if p.is_file()]
    paths += [out / name for name in ('credits.json', 'notices.txt', 'docs/offline-docs.json') if (out / name).is_file()]
    for path in sorted(paths):
        digest.update(path.relative_to(out).as_posix().encode() + b'\0')
        with path.open('rb') as source:
            digest.update(hashlib.file_digest(source, 'sha256').digest())
    return digest.hexdigest()[:16]

# parts of the web runtime that only the browser's engine needs
BROWSER_RUNTIME = ('lean-worker.js', 'library-fs.js', 'library-worker.mjs', 'transport-worker.mjs', 'ring.mjs', 'browser-support.mjs')

def native_bundles(index, games, console):
    """Adds the names of their bundles to the games and the console; returns {name: 'FILE SHA256
    UNPACKED_BYTES'}, as ios/engine/lean-offline.h takes them"""
    entries = {f"{g['owner']}/{g['repo']}".lower(): g for g in index['games']}
    for game in games:
        entry = entries[f"{game['owner']}/{game['repo']}".lower()]
        if entry['leanPath'] != game['leanPath']: sys.exit(f"{entry['repo']}: the bundles are of other content")
        game['bundles'] = entry['bundles']
    if index['console']['leanPath'] != console['leanPath']: sys.exit("The console's bundles are of other content")
    console['bundles'] = index['console']['bundles']
    return {b['file']: f"{b['file']} {b['sha256']} {b['unpacked']}" for b in index['bundles']}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--client', type=Path, required=True, help='built desktop client/dist')
    engines = parser.add_mutually_exclusive_group(required=True)
    engines.add_argument('--engine', type=Path, help='engine/build-lean-web.sh output')
    engines.add_argument('--bundles', type=Path, help="the index.json of the APK's bundles (content/make_bundles.py)")
    parser.add_argument('--content', type=Path, required=True, help='content/build_game.py output (unpacked tree)')
    parser.add_argument('--credits', type=Path, required=True, help='credits/make_credits.py output')
    parser.add_argument('--docs', type=Path)
    parser.add_argument('--console', type=Path, required=True, help='console/build-console.sh output')
    parser.add_argument('--out', type=Path, required=True, help='new, empty output directory')
    args = parser.parse_args()
    engine = json.loads((args.engine / 'engine.json').read_text()) if args.engine else None
    if engine and (engine.get('pointerBits') != 64 or not engine.get('gmp')):
        parser.error('The packaged libraries require a 64-bit GMP engine.')
    games = json.loads((args.content / 'games.json').read_text())
    catalog_spec = json.loads((HERE.parent / 'content/games.json').read_text())
    metadata = {f"{g['owner']}/{g['repo']}".lower(): g for g in catalog_spec['games']}
    for game in games:
        spec = metadata.get(f"{game['owner']}/{game['repo']}".lower(), {})
        game['credits'] = dict(spec['credits'], url=spec['url']) if spec.get('credits') else None
    if not games: parser.error('No games built')
    for game in games:
        if engine and game['leanGithash'] != engine['leanGithash']:
            parser.error(f"Engine/library commit mismatch: {game['owner']}/{game['repo']}")
    for f in ('lean.js', 'lean.wasm'):
        if engine and not (args.engine / f).is_file(): parser.error(f'Missing engine: {f}')
    if args.out.exists() and any(args.out.iterdir()): parser.error('--out must be empty (to avoid stale engine/library files)')
    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    copy_tree(args.client, out, dirs_exist_ok=True)
    copy_tree(HERE / 'runtime', out / 'runtime')
    engine_path = None
    for f in ('boot.mjs', 'console-boot.mjs'): shutil.copyfile(HERE / f, out / f)
    if engine:
        # Stable content URLs let the browser cache the large engine across worker
        # restarts/reloads. Hash both files: a glue-only fix must change the URL too.
        engine_hash = hashlib.sha256()
        for name in ('lean.js', 'lean.wasm'):
            engine_hash.update(name.encode() + b'\0')
            with (args.engine / name).open('rb') as source:
                while chunk := source.read(1024 * 1024): engine_hash.update(chunk)
        engine_path = f'engine/{engine_hash.hexdigest()}/'
        copy_tree(args.engine, out / engine_path)
        for f in ('service-worker.mjs', 'serve.py'): shutil.copyfile(HERE / f, out / f)
        shutil.copyfile(HERE / 'README-bundle.txt', out / 'README.txt')
    else:
        for f in BROWSER_RUNTIME: (out / 'runtime' / f).unlink()
        for path in (HERE.parent / 'ios/pages').glob('*.mjs'): shutil.copyfile(path, out / 'runtime' / path.name)
    for f in ('credits.json', 'notices.txt'):
        shutil.copyfile(args.credits / f, out / f)
    credits = json.loads((out / 'credits.json').read_text())
    credits['games'] = [dict(g.get('credits') or {}, id=f"{g['owner']}/{g['repo']}", title=g['title']) for g in games]
    (out / 'credits.json').write_text(json.dumps(credits, ensure_ascii=False))
    copy_tree(args.console, out / 'console')
    # for the course and the levels, as in the APK (scripts/apk-inputs.sh)
    (out / 'console/sessions.js').rename(out / 'console-sessions.js')
    console_levels.write(args.content, out / 'console-levels')
    console_index = (out / 'console/index.html').read_text().replace('<script src="console.js"></script>', '<script type="module" src="../console-boot.mjs"></script>')
    (out / 'console/index.html').write_text(console_index)
    font = next((out / 'assets').glob('JuliaMono-Regular*.ttf'))
    shutil.copyfile(font, out / 'console/JuliaMono-Regular.ttf')
    if engine:
        with (out / 'console/console.css').open('a') as css: css.write('\nbody{font-size:16px}\n@media(min-width:1000px){#return,#status,#log,#continue-bar{margin-right:420px}#input-area{position:fixed;right:0;top:48px;bottom:0;width:420px;border-left:1px solid var(--line)}#input{min-height:240px}}\n')
    if args.docs: shutil.copytree(args.docs, out / 'docs')
    tree = args.content / 'tree'
    if engine: (out / 'packs').mkdir()
    units = {}
    library_index = {'version': 1, 'packs': {}, 'files': {}}
    def pack_unit(unit, game_dir=None):
        if unit not in units:
            paths = sorted(p for p in (tree / unit).rglob('*') if p.is_file() and (unit != game_dir or p.relative_to(tree / unit).parts[0] != 'lib'))
            if not paths: parser.error(f'Missing content unit: {unit}')
            tag = hashlib.sha256(unit.encode()).hexdigest()[:16]
            units[unit] = packs_for(tree, paths, out, tag, index=library_index)
        return units[unit]
    catalog = catalog_spec['catalog']
    order = {gid.lower(): (i, j, group['group']) for i, group in enumerate(catalog) for j, gid in enumerate(group['games'])}
    games.sort(key=lambda g: order.get(f"{g['owner']}/{g['repo']}".lower(), (999, 999, ''))[:2])
    for game in games:
        game['group'] = order.get(f"{game['owner']}/{game['repo']}".lower(), (999, 999, None))[2]
        game['packs'] = []
        for unit in [*game['leanPath'], game['dir']] if engine else []:
            game['packs'].extend(pack_unit(unit, game['dir']))
        # Static API files and sources, outside the compressed engine filesystem.
        shutil.copytree(tree / game['dir'], out / 'content' / game['dir'],
                        ignore=shutil.ignore_patterns('lib'), dirs_exist_ok=True)
    index = (out / 'index.html').read_text()
    entry = re.search(r'<script\b[^>]*type="module"[^>]*src="([^"]+)"[^>]*></script>', index)
    if not entry: parser.error('Cannot find client module entry in index.html')
    client_entry = entry.group(1).lstrip('/')
    index = index[:entry.start()] + '<script type="module" src="./boot.mjs"></script>' + index[entry.end():]
    index = index.replace('"/assets/', '"./assets/').replace('href="/', 'href="./').replace('<body>', '<body><p id="boot-status" role="status" style="padding:2rem;font:1rem system-ui">Starting Lean Offline…</p>')
    (out / 'index.html').write_text(index)
    for path in (out / 'assets').glob('*.css'):
        path.write_text(path.read_text().replace('url(/assets/', 'url(./'))
    (out / '.nojekyll').touch()
    console_path = console_lean_path(tree)
    console = {
        'dir': 'console', 'options': {}, 'leanPath': console_path,
        'packs': sorted({pack for unit in console_path if engine for pack in pack_unit(unit)}),
    }
    if engine: (out / 'library-index.json').write_text(json.dumps(library_index, separators=(',', ':')))
    manifest = {'engine': engine, 'enginePath': engine_path, 'clientEntry': client_entry, 'games': games, 'console': console, 'hasDocs': bool(args.docs), 'libraryIndex': 'library-index.json',
                'contentVersion': content_version(out)}
    if not engine:
        manifest['bundles'] = native_bundles(json.loads(args.bundles.read_text()), games, console)
        for page in ('index.html', 'console/index.html', 'reading/index.html'):
            if not (out / page).is_file(): continue
            html = (out / page).read_text()
            # iOS would zoom in on each text field with small text
            html, count = re.subn(r'(<meta\s+name="viewport"\s+content=")[^"]*"', r'\1width=device-width, initial-scale=1, maximum-scale=1"', html)
            if count != 1: parser.error(f'{page}: {count} viewports')
            if page == 'reading/index.html':
                html = html.replace('<head>', '<head><script type="module" src="../runtime/page.mjs"></script>', 1)
            (out / page).write_text(html)
    (out / 'runtime.json').write_text(json.dumps(manifest, indent=1))
    pwa = json.loads((out / 'manifest.json').read_text())
    pwa.update(name='Lean Offline', short_name='Lean Offline', start_url='./', scope='./', id='./')
    for icon in pwa.get('icons', []): icon['src'] = icon['src'].lstrip('/')
    (out / 'manifest.json').write_text(json.dumps(pwa, indent=1))
    print(f'Static bundle: {out.resolve()}')
    if engine: print(f'Run: python3 {out / "serve.py"} {out}')

if __name__ == '__main__': main()
