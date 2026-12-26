#!/usr/bin/env python3
"""Compare a built APK's shared catalog/game data with a desktop bundle.

  check_package_parity.py APK WEB_DIRECTORY [--game OWNER/REPO ...] [--allow-no-reader]

Checks all catalog entries, the shared reader and the console's code of the levels, and byte-compares selected games' JSON data, static
translations and Lean sources. Native/Wasm executables and filtered olean files
have different representations and need separate runtime tests.
"""
import argparse
import io
import json
from pathlib import Path
import tarfile
from zipfile import ZipFile


def identity(game):
    return f"{game['owner']}/{game['repo']}".lower()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('apk', type=Path)
    parser.add_argument('web', type=Path)
    parser.add_argument('--game', action='append', default=[])
    parser.add_argument('--allow-no-reader', action='store_true',
                        help="Allow both packages to omit the reader or the console's assets when comparing older releases.")
    args = parser.parse_args()
    web = json.loads((args.web / 'runtime.json').read_text())
    wanted = {g.lower() for g in args.game} or {identity(g) for g in web['games']}
    if wanted - {identity(g) for g in web['games']}:
        parser.error('Unknown game selection')
    compared = 0
    reader_compared = 0
    with ZipFile(args.apk) as apk:
        reader = args.web / 'reading'
        native_reader = {name.removeprefix('assets/client/reading/') for name in apk.namelist()
                         if name.startswith('assets/client/reading/') and not name.endswith('/')}
        browser_reader = {p.relative_to(reader).as_posix() for p in reader.rglob('*') if p.is_file()}
        assert native_reader == browser_reader, 'Reader asset list differs'
        if browser_reader or not args.allow_no_reader:
            required = {'index.html', 'app.js', 'notebook.js', 'style.css', 'course.json', 'Examples.lean',
                        'fonts/DejaVuSansMono.ttf', 'fonts/reader-ko.woff2', 'fonts/reader-zh.woff2'}
            assert required <= browser_reader, f'Missing reader assets: {sorted(required - browser_reader)}'
        for name in sorted(browser_reader):
            assert apk.read('assets/client/reading/' + name) == (reader / name).read_bytes(), f'Reader differs: {name}'
            reader_compared += 1
        # what opens a lesson's or a level's code in the console
        native_console = {name.removeprefix('assets/client/') for name in apk.namelist()
                          if name.startswith('assets/client/console-') and not name.endswith('/')}
        browser_console = {p.relative_to(args.web).as_posix() for pattern in ('console-sessions.js', 'console-levels/**/*')
                           for p in args.web.glob(pattern) if p.is_file()}
        assert native_console == browser_console, 'Console asset list differs'
        if browser_console or not args.allow_no_reader:
            required = {'console-sessions.js', *(f'console-levels/{identity(g)}.json' for g in web['games'])}
            assert required <= browser_console, f'Missing console assets: {sorted(required - browser_console)}'
        for name in sorted(browser_console):
            assert apk.read('assets/client/' + name) == (args.web / name).read_bytes(), f'Console asset differs: {name}'
        index = json.loads(apk.read('assets/content/index.json'))
        assert [identity(g) for g in index['games']] == [identity(g) for g in web['games']], 'Catalog order differs'
        for native, browser in zip(index['games'], web['games']):
            for key in ('owner', 'repo', 'dir', 'revision', 'toolchain', 'group', 'options', 'leanPath', 'modules'):
                assert native.get(key) == browser.get(key), f'{identity(native)}: {key} differs'
            assert native['credits'] == browser['credits'], f'{identity(native)}: credits differ'
        found = set()
        for bundle in index['bundles']:
            unit = bundle['unit']
            if not unit.startswith('games/') or unit.removeprefix('games/') not in wanted:
                continue
            with tarfile.open(fileobj=io.BytesIO(apk.read('assets/content/' + bundle['file'])), mode='r:xz') as archive:
                for member in archive:
                    if not member.isfile() or Path(member.name).suffix.lower() not in ('.json', '.lean', '.png', '.jpg', '.webp', '.svg'):
                        continue
                    relative = Path(member.name)
                    assert not relative.is_absolute() and '..' not in relative.parts, 'Unsafe bundle member'
                    browser_file = args.web / 'content' / relative
                    assert browser_file.read_bytes() == archive.extractfile(member).read(), f'Content differs: {relative}'
                    compared += 1
            found.add(unit.removeprefix('games/'))
        assert found == wanted, f'Missing game bundles: {wanted - found}'
    print(f'{len(web["games"])} catalog entries match in order, groups, pins, options, libraries and credits; '
          f'{compared} JSON/source/image files match across {len(found)} games.')
    if reader_compared:
        print(f'{reader_compared} shared reader assets match byte-for-byte, including course and locales.')
    if browser_console:
        print(f"{len(browser_console)} assets for the console match byte-for-byte: its sessions and the levels' code.")


if __name__ == '__main__':
    main()
