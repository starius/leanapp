"""Exercise real packaging with small synthetic content, including nested hosting."""
import gzip
import importlib.util
import struct
import tempfile
import unittest
from pathlib import Path
spec = importlib.util.spec_from_file_location('package_web', Path(__file__).parents[1] / 'package.py')
package_web = importlib.util.module_from_spec(spec)
spec.loader.exec_module(package_web)

class PacksTest(unittest.TestCase):
    def test_roundtrip_paths_and_binary_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'tree'; root.mkdir()
            out = Path(tmp) / 'out'; (out / 'packs').mkdir(parents=True)
            paths = [root / 'core/Init.olean', root / 'game/世界.lean']
            for i, path in enumerate(paths):
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(bytes(range(256)) + str(i).encode())
            index = {'packs': {}, 'files': {}}
            packs = package_web.packs_for(root, paths, out, 'test', index=index)
            data = gzip.decompress((out / packs[0]).read_bytes())
            raw_data = data
            decoded = {}
            while data:
                path_size, size = struct.unpack('<II', data[:8]); data = data[8:]
                name = data[:path_size].decode(); data = data[path_size:]
                decoded[name] = data[:size]; data = data[size:]
            self.assertEqual(decoded, {p.relative_to(root).as_posix(): p.read_bytes() for p in paths})
            import hashlib
            for path, (pack, offset, size) in index['files'].items():
                self.assertEqual(raw_data[offset:offset+size], (root / path).read_bytes())
                self.assertEqual(index['packs'][pack]['size'], len(raw_data))
                self.assertEqual(index['packs'][pack]['sha256'], hashlib.sha256((out / pack).read_bytes()).hexdigest())
            before = (out / packs[0]).read_bytes()
            package_web.packs_for(root, paths, out, 'test')
            self.assertEqual(before, (out / packs[0]).read_bytes())


class BundleTest(unittest.TestCase):
    def test_static_bundle_and_engine_version_guard(self):
        import json
        import subprocess
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            client, engine, content, console, credits = [root / n for n in ('client', 'engine', 'content', 'console', 'credits')]
            for path in (client / 'assets', engine, content, console, credits): path.mkdir(parents=True, exist_ok=True)
            (client / 'index.html').write_text('<html><head><link rel="manifest" href="/manifest.json"><script type="module" src="/assets/client.js"></script></head><body><div id="root"></div></body></html>')
            (client / 'assets/client.js').write_text('// packaging fixture only')
            (client / 'assets/JuliaMono-Regular-test.ttf').write_bytes(b'font fixture')
            (client / 'manifest.json').write_text('{"icons":[{"src":"/logo192.png"}]}')
            (engine / 'engine.json').write_text(json.dumps({'pointerBits': 64, 'gmp': True, 'leanGithash': 'test-revision'}))
            for name in ('lean.js', 'lean.wasm'): (engine / name).write_bytes(b'packaging fixture; never executed')
            (console / 'index.html').write_text('<script src="console.js"></script>')
            (console / 'console.css').write_text('body{}')
            (console / 'sessions.js').write_text('// sessions fixture')
            (credits / 'credits.json').write_text('{"groups":[]}')
            (credits / 'notices.txt').write_text('test notices')
            game_dir = 'games/alice/test'
            core = 'lean/4.36.0/core@test'
            # Another game's GameServer revision; neither belongs on the console's path.
            server, other_server = 'lean/4.36.0/GameServer@aaa', 'lean/4.36.0/GameServer@bbb'
            tree = content / 'tree'
            for name in (f'{game_dir}/lib/Game.olean', f'{core}/Init.olean', f'{game_dir}/.lake/gamedata/game.json',
                         f'{server}/GameServer.olean', f'{other_server}/GameServer.olean'):
                path = tree / name; path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(b'fixture')
            gamedata = tree / game_dir / '.lake/gamedata'
            (gamedata / 'game.json').write_text('{"worldSize":{"One":1}}')
            (gamedata / 'level__One__1.json').write_text('{"module":"Game.L1","statementName":""}')
            (tree / game_dir / 'Game').mkdir()
            (tree / game_dir / 'Game/L1.lean').write_text('import GameServer\nLevel 1\nopen Nat\nStatement : 1 = 1 := by\n  rfl\n')
            games = [{'owner': 'alice', 'repo': 'test', 'title': 'Test', 'dir': game_dir, 'leanPath': [f'{game_dir}/lib', core, server], 'leanGithash': 'test-revision'}]
            (content / 'games.json').write_text(json.dumps(games))
            # Real Nix inputs have read-only directories and files. Packaging edits
            # copied HTML/CSS and adds console assets without changing those inputs.
            for directory in (client, console):
                for path in directory.rglob('*'):
                    path.chmod(0o555 if path.is_dir() else 0o444)
                directory.chmod(0o555)
            command = ['python3', str(Path(__file__).parents[1] / 'package.py'), '--client', str(client), '--engine', str(engine), '--content', str(content), '--console', str(console), '--credits', str(credits)]
            out = root / 'out'
            subprocess.run([*command, '--out', str(out)], check=True, capture_output=True)
            runtime = json.loads((out / 'runtime.json').read_text())
            engine_path = runtime['enginePath']
            self.assertRegex(engine_path, r'^engine/[0-9a-f]{64}/$')
            self.assertEqual((out / engine_path / 'lean.wasm').read_bytes(), (engine / 'lean.wasm').read_bytes())
            self.assertEqual(runtime['console']['leanPath'], [core])
            library = json.loads((out / 'library-index.json').read_text())['files']
            self.assertEqual(runtime['console']['packs'], [library[core + '/Init.olean'][0]])
            self.assertEqual(runtime['libraryIndex'], 'library-index.json')
            self.assertRegex(runtime['contentVersion'], r'^[0-9a-f]{16}$')
            self.assertIn(core + '/Init.olean', json.loads((out / 'library-index.json').read_text())['files'])
            self.assertTrue(all((out / pack).is_file() for pack in runtime['games'][0]['packs']))
            self.assertEqual(json.loads((out / 'manifest.json').read_text())['icons'][0]['src'], 'logo192.png')
            self.assertIn('href="./manifest.json"', (out / 'index.html').read_text())
            self.assertTrue((out / '.nojekyll').exists())
            self.assertFalse((out / 'content' / game_dir / 'lib').exists())
            self.assertIn('../console-boot.mjs', (out / 'console/index.html').read_text())
            # for the course and the levels: the console's sessions and the code of the levels
            self.assertEqual((out / 'console-sessions.js').read_text(), '// sessions fixture')
            self.assertFalse((out / 'console/sessions.js').exists())
            self.assertEqual(json.loads((out / 'console-levels/alice/test.json').read_text()),
                             {'One': [{'header': 'import GameServer', 'setup': 'open Nat', 'statement': 'example : 1 = 1 := by'}]})
            # A glue-only change must invalidate engine URLs, despite a matching
            # Lean revision and the fixed timestamps of Nix source files.
            (engine / 'lean.js').write_bytes(b'new glue with the same Lean revision')
            newer = root / 'newer'
            subprocess.run([*command, '--out', str(newer)], check=True, capture_output=True)
            self.assertNotEqual(json.loads((newer / 'runtime.json').read_text())['enginePath'], engine_path)
            self.assertEqual(json.loads((newer / 'runtime.json').read_text())['contentVersion'], runtime['contentVersion'])
            # a changed level or text must change the URLs of the bundle's mutable files
            (gamedata / 'game.json').write_text('{"worldSize":{"One":1},"title":"changed"}')
            changed = root / 'changed'
            subprocess.run([*command, '--out', str(changed)], check=True, capture_output=True)
            self.assertNotEqual(json.loads((changed / 'runtime.json').read_text())['contentVersion'], runtime['contentVersion'])
            games[0]['leanGithash'] = 'different-revision'
            (content / 'games.json').write_text(json.dumps(games))
            bad = subprocess.run([*command, '--out', str(root / 'bad')], capture_output=True, text=True)
            self.assertNotEqual(bad.returncode, 0)
            self.assertIn('Engine/library commit mismatch', bad.stderr)

class NativeBundlesTest(unittest.TestCase):
    """The iPhone version: the page names the APK's bundles to the app"""
    INDEX = {'bundles': [{'file': 'a.tar.xz', 'sha256': '0a', 'unpacked': 7}, {'file': 'b.tar.xz', 'sha256': '0b', 'unpacked': 9}],
             'games': [{'owner': 'alice', 'repo': 'test', 'leanPath': ['x'], 'bundles': ['a.tar.xz', 'b.tar.xz']}],
             'console': {'leanPath': ['y'], 'bundles': ['b.tar.xz']}}

    def test_games_and_console_get_their_bundles(self):
        games, console = [{'owner': 'Alice', 'repo': 'Test', 'leanPath': ['x']}], {'leanPath': ['y']}
        self.assertEqual(package_web.native_bundles(self.INDEX, games, console),
                         {'a.tar.xz': 'a.tar.xz 0a 7', 'b.tar.xz': 'b.tar.xz 0b 9'})
        self.assertEqual(games[0]['bundles'], ['a.tar.xz', 'b.tar.xz'])
        self.assertEqual(console['bundles'], ['b.tar.xz'])

    def test_bundles_of_other_content_fail(self):
        with self.assertRaisesRegex(SystemExit, 'test: the bundles are of other content'):
            package_web.native_bundles(self.INDEX, [{'owner': 'alice', 'repo': 'test', 'leanPath': ['z']}], {'leanPath': ['y']})
        with self.assertRaisesRegex(SystemExit, "console's bundles"):
            package_web.native_bundles(self.INDEX, [], {'leanPath': ['z']})

class ConsolePathTest(unittest.TestCase):
    """The APK's rule (content/console_path.py), which the web console shares."""
    def tree(self, tmp, units):
        for unit in units: (Path(tmp) / 'lean/4.36.0' / unit).mkdir(parents=True)
        return Path(tmp)

    def test_core_first_without_game_packages(self):
        with tempfile.TemporaryDirectory() as tmp:
            tree = self.tree(tmp, ['Mathlib@m', 'GameServer@a', 'GameServer@b', 'i18n@i', 'core@c', 'Batteries@b'])
            self.assertEqual(package_web.console_lean_path(tree),
                             ['lean/4.36.0/core@c', 'lean/4.36.0/Batteries@b', 'lean/4.36.0/Mathlib@m'])

    def test_two_revisions_of_a_package_fail(self):
        with tempfile.TemporaryDirectory() as tmp:
            tree = self.tree(tmp, ['core@c', 'Mathlib@a', 'Mathlib@b'])
            with self.assertRaisesRegex(SystemExit, 'two revisions of Mathlib'):
                package_web.console_lean_path(tree)

if __name__ == '__main__': unittest.main()
